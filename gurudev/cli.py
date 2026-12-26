#!/usr/bin/env python3
"""
GuruDev® CLI — Interface de linha de comando
Uso:
    gurudev run [opcoes] arquivo.guru [argumentos do programa]
    gurudev check arquivo.guru
    gurudev matriz [opcoes] arquivo.guru
    gurudev compilar [opcoes] arquivo.guru
    gurudev executar [opcoes] arquivo.gurub [argumentos do programa]
    gurudev repl [--debug]
    gurudev --version
    gurudev test
"""

import sys
import os

# Garante que o diretorio do repo esta no path (para rodar sem pip install)
_repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _repo_dir not in sys.path:
    sys.path.insert(0, _repo_dir)


# Niveis de chamada aninhada que `gurudev run` garante ao programa.
MAX_RECURSAO_CLI = 1000

# Opcoes de `gurudev run`, sempre antes do arquivo. Tudo o que vem depois do
# arquivo pertence ao programa (gurudev run --debug prog.guru -n 5).
_RUN_COM_VALOR = ("--max-recursao", "--raiz-arquivos")
_RUN_SEM_VALOR = (
    "--debug",
    "--allow-python-subescrita",
    "--sem-arquivos",
    "--significancia",
    "--matriz-estrita",
)


def main():
    _preparar_saida()
    args = sys.argv[1:]

    if not args or args[0] in ("help", "-h", "--help"):
        _print_help()
        return

    if args[0] in ("-v", "--version"):
        from gurudev import __version__

        print(f"GuruDev v{__version__} (Hubstry-DeepTech)")
        return

    if args[0] == "run":
        _run_file(args[1:])
        return

    if args[0] == "check":
        _check_file(args[1:])
        return

    if args[0] == "matriz":
        _matriz(args[1:])
        return

    if args[0] == "compilar":
        _compilar(args[1:])
        return

    if args[0] == "executar":
        _executar(args[1:])
        return

    if args[0] == "repl":
        _run_repl(args[1:])
        return

    if args[0] == "test":
        _run_tests()
        return

    # Default: treat as file path
    if args[0].endswith(".guru"):
        _run_file(args)
        return

    print(f"gurudev: comando desconhecido '{args[0]}'")
    print("Digite 'gurudev help' para ajuda.")
    sys.exit(1)


def _preparar_saida():
    """Caractere sem representacao no terminal vira escape, nao erro.

    A codificacao do terminal nao e alterada.
    """
    for fluxo in (sys.stdout, sys.stderr):
        reconfigurar = getattr(fluxo, "reconfigure", None)
        if reconfigurar is not None:
            try:
                reconfigurar(errors="backslashreplace")
            except (ValueError, OSError):
                pass


def _print_help():
    from gurudev import __version__

    print()
    print("  GuruDev® — Linguagem Ontologica de Programacao")
    print(f"  Hubstry-DeepTech | v{__version__}")
    print()
    print("  Uso:")
    print("    gurudev run [opcoes] <arquivo.guru> [argumentos do programa]")
    print("    gurudev check <arquivo.guru>  Confere o programa sem executar")
    print("    gurudev matriz [opcoes] <arquivo.guru>  Mostra a GuruMatrix")
    print("        opcoes: --json, --celula=i,j,k,t,l, --plano=eixo=valor,...")
    print("    gurudev compilar [opcoes] <arquivo.guru>  Gera arquivo.gurub ao lado")
    print("        opcoes: --saida=ARQUIVO.gurub, --autoria=TEXTO")
    print("    gurudev executar [opcoes] <arquivo.gurub> [argumentos do programa]")
    print("        opcoes: --sem-arquivos, --raiz-arquivos=PASTA, --max-recursao=N,")
    print("                --max-passos=N (limite de saltos e chamadas),")
    print("                --rastro (visitas a cada coordenada da GuruMatrix)")
    print("    gurudev repl                Inicia o REPL interativo")
    print("    gurudev test                Roda a suite de testes")
    print("    gurudev --version           Mostra a versao")
    print("    gurudev help                Mostra esta ajuda")
    print()
    print("  Opcoes de run (sempre antes do arquivo):")
    print("    --allow-python-subescrita   Executa subescritas Python")
    print("    --sem-arquivos              Programa nao le nem grava arquivos")
    print("    --raiz-arquivos=PASTA       Limita arquivos e importacoes a PASTA")
    print(f"    --max-recursao=N            Chamadas aninhadas ({MAX_RECURSAO_CLI})")
    print("    --significancia             Mostra o bloco Quantum Results ao final")
    print("    --matriz-estrita            Sem efeito; fora dos eixos ja e erro")
    print("    --debug                     Diagnostico do analisador")
    print()
    print("  Tudo o que vem depois do arquivo pertence ao programa, inclusive o")
    print("  que comeca com '-', e chega por args() como lista de String.")
    print()
    print("  Codigo de saida: 0 em sucesso, 1 em erro, ou o valor de sair(n).")
    print()
    print("  Exemplos:")
    print("    gurudev run hello.guru")
    print("    gurudev run contar.guru --top 3 texto.txt")
    print("    gurudev run --sem-arquivos filtro.guru -n 5")
    print("    gurudev run --allow-python-subescrita quantum_demo.guru")
    print("    gurudev check hello.guru")
    print("    gurudev compilar hello.guru")
    print("    gurudev executar hello.gurub a b")
    print("    gurudev repl")
    print()


def _separar_argumentos(args, com_valor=_RUN_COM_VALOR, sem_valor=_RUN_SEM_VALOR):
    """(opcoes, arquivo, argumentos do programa).

    As opcoes do gurudev vem antes do arquivo. Tudo o que vem depois do
    arquivo pertence ao programa, inclusive o que comeca com `-`:
    `gurudev run --debug p.guru -n 5 --debug` entrega `-n 5 --debug` a
    args(). Opcao com valor aceita `--nome=valor` e `--nome valor`. Opcao
    desconhecida antes do arquivo encerra com erro.
    """
    opcoes, arquivo, programa = {}, None, []
    i = 0
    while i < len(args):
        atual = args[i]
        nome, sinal, valor = atual.partition("=")
        if nome in com_valor:
            if not sinal:
                i += 1
                valor = args[i] if i < len(args) else None
            opcoes[nome] = valor
        elif atual in sem_valor:
            opcoes[atual] = True
        elif atual.startswith("-") and atual != "-":
            print(f"gurudev: opcao desconhecida '{atual}'.")
            print("As opcoes do gurudev vem antes do arquivo; veja 'gurudev help'.")
            sys.exit(1)
        else:
            arquivo = atual
            programa = list(args[i + 1 :])
            break
        i += 1
    return opcoes, arquivo, programa


def _exigir_arquivo(comando, filepath, extensao=".guru"):
    if not filepath:
        print(f"gurudev {comando}: especifique um arquivo {extensao}")
        print(f"Uso: gurudev {comando} <arquivo{extensao}>")
        sys.exit(1)

    if not os.path.exists(filepath):
        print(f"gurudev: arquivo '{filepath}' nao encontrado.")
        sys.exit(1)

    if not filepath.endswith(extensao):
        print(f"gurudev: esperado arquivo {extensao}, got '{filepath}'")
        sys.exit(1)


def _ler_fonte(filepath):
    """Texto do arquivo, ou encerra com mensagem se nao puder ser lido."""
    try:
        with open(filepath, "r", encoding="utf-8", newline="") as f:
            return f.read()
    except UnicodeDecodeError:
        print(f"gurudev: '{filepath}' nao esta em UTF-8.")
    except OSError:
        print(f"gurudev: nao foi possivel ler '{filepath}'.")
    sys.exit(1)


def _inteiro_da_opcao(opcoes, nome, padrao, minimo, maximo):
    if nome not in opcoes:
        return padrao
    try:
        valor = int(opcoes[nome])
    except (TypeError, ValueError):
        valor = None
    if valor is None or not minimo <= valor <= maximo:
        print(f"gurudev: {nome} espera um inteiro entre {minimo} e {maximo}.")
        sys.exit(1)
    return valor


def _permissoes_da_cli(opcoes):
    from gurudev.sistema import Permissoes

    if "--sem-arquivos" in opcoes:
        # sem ler nem gravar dados; os modulos do proprio programa continuam
        return Permissoes(importar=True, raiz=opcoes.get("--raiz-arquivos"))
    raiz = opcoes.get("--raiz-arquivos")
    if "--raiz-arquivos" in opcoes and (not raiz or not os.path.isdir(raiz)):
        print("gurudev: --raiz-arquivos espera uma pasta existente.")
        sys.exit(1)
    return Permissoes.todas(raiz=raiz)


def _mostrar_erro(e):
    """Mensagem de erro de execucao; a primeira linha mantem o formato antigo."""
    from gurudev.erros import GuruDevError

    if isinstance(e, GuruDevError):
        print(f"gurudev: erro em runtime — {type(e).__name__}: {e}")
        if e.onde():
            print(f"  em {e.onde()}")
    else:
        # Falha do proprio interpretador: nao mostra pilha do Python.
        print(
            "gurudev: erro em runtime — erro interno do interpretador "
            f"({type(e).__name__}). Por favor, relate este caso."
        )


def _com_pilha(funcao, niveis):
    """Roda `funcao(niveis)` com pilha propria; com menos niveis se faltar pilha.

    A reducao e avisada na saida de erro, para nao misturar com o programa.
    """
    from gurudev import pilha

    while True:
        try:
            return pilha.executar_com_pilha(lambda: funcao(niveis), niveis)
        except RuntimeError as erro:
            if "pilha" not in str(erro) or niveis <= 100:
                raise
            pedidos = niveis
            niveis //= 2
            if not pilha.cabe_na_pilha(pedidos):
                niveis = pilha.niveis_garantidos(pilha.PILHA_MAXIMA)
            print(
                f"gurudev: aviso: a pilha nao comporta {pedidos} chamadas "
                f"aninhadas neste sistema; o limite passa a {niveis}",
                file=sys.stderr,
            )


def _encerrar(codigo):
    """Esvazia a saida e encerra; cano fechado (| head) nao e erro."""
    try:
        sys.stdout.flush()
    except (BrokenPipeError, ValueError):
        pass
    if codigo:
        sys.exit(codigo)


def _run_file(args):
    opcoes, filepath, args_programa = _separar_argumentos(args)
    debug = "--debug" in opcoes
    allow_python_subescrita = "--allow-python-subescrita" in opcoes

    _exigir_arquivo("run", filepath)
    max_recursao = _inteiro_da_opcao(
        opcoes, "--max-recursao", MAX_RECURSAO_CLI, 1, 100000
    )
    permissoes = _permissoes_da_cli(opcoes)

    from gurudev.parser import parse
    from gurudev.interpreter import Interpreter

    source = _ler_fonte(filepath)

    ast = parse(source, debug=debug)
    if ast is None:
        print("gurudev: falha no parsing — AST vazia.")
        print(f"  em {filepath}")
        sys.exit(1)

    # GuruMatrix: valor fora dos eixos impede a execucao, como em check, matriz
    # e compilar. --matriz-estrita segue aceita, mas ja nao muda nada.
    from gurudev.gurumatrix import validar

    fora_dos_eixos = validar(ast, filepath)
    for problema in fora_dos_eixos:
        print(f"gurudev: erro: {filepath}: {problema}", file=sys.stderr)
    if fora_dos_eixos:
        print("gurudev: coordenada da GuruMatrix fora dos eixos; nada foi executado.")
        sys.exit(1)

    def executar(niveis):
        interp = Interpreter(
            max_recursao=niveis,
            allow_foreign_exec=allow_python_subescrita,
            permissoes=permissoes,
            argumentos=args_programa,
        )
        interp.definir_arquivo_principal(filepath)
        try:
            interp.interpretar(ast)
        except BrokenPipeError:
            return 0
        except Exception as e:
            _mostrar_erro(e)
            return 1
        if interp.codigo_saida is not None:
            return interp.codigo_saida
        if "--significancia" in opcoes:
            _mostrar_resultados_quanticos(interp)
        return 0

    try:
        codigo = _com_pilha(executar, max_recursao)
    except KeyboardInterrupt:
        print("gurudev: interrompido.")
        codigo = 130
    _encerrar(codigo)


def _mostrar_resultados_quanticos(interp):
    # ---- Quantum Output: R5 + R6 + QuantumResult ----
    if interp.significance_vectors or interp.quantum_results:
        for sv in interp.significance_vectors:
            if "r6_hexarrelacional" in sv and not interp.quantum_results:
                qr = interp.dispatch_quantico(
                    operacao="quantum_" + (sv.get("gm_paradigma") or "unknown"),
                    nome=sv.get("gm_paradigma"),
                    n_qubits=2,
                    shots=1024,
                )
        print()
        print("=" * 60)
        print("  GuruDev (R) Quantum Results")
        print("=" * 60)
        for i, sv in enumerate(interp.significance_vectors):
            print(f"\n[Bloco {i+1}] R5 (Vetor de Significancia):")
            print("  (valores derivados de hash dos rotulos; nao medem significado)")
            print(f'  vector:  {sv["vector"]}')
            print(f'  norm:    {sv["norm"]}')
            print(
                f'  gm:      ontologia={sv["gm_ontologia"]} | campo={sv["gm_campo"]} | '
                f'hermeneutica={sv["gm_hermeneutica"]} | tempo={sv["gm_tempo"]} | '
                f'paradigma={sv["gm_paradigma"]}'
            )
            if "r6_hexarrelacional" in sv:
                print(f'  R6 (Hexarrelacional): {sv["r6_hexarrelacional"]}')
                print(f'  R6 norm:   {sv["r6_norm"]}')
                print(f'  R6 fonte:  {sv["r6_fonte"]}')
        for i, qr in enumerate(interp.quantum_results):
            print(f"\n[QR {i+1}] QuantumResult:")
            print(f"  operacao:      {qr.operacao}")
            print(f"  delegacao:     {qr.delegacao_tipo}")
            print(f"  entropy:       {qr.entropy:.6f}")
            print(f"  distribution:  {qr.distribution}")
            print(f"  most_likely:   {qr.most_likely()}")
            if qr.is_error:
                print(f"  ERRO:          {qr.erro}")
        print()


def _matriz(args):
    """gurudev matriz: classifica o programa na GuruMatrix, sem executar."""
    import json

    opcoes, filepath, extras = _separar_argumentos(
        args, ("--celula", "--plano"), ("--json",)
    )
    _exigir_arquivo("matriz", filepath)
    if extras:
        print(f"gurudev matriz: argumento inesperado '{extras[0]}'")
        sys.exit(1)

    from gurudev.gurumatrix import ErroDeEixo, GuruMatrix, classificar
    from gurudev.verificacao import verificar_arquivo

    resultado = verificar_arquivo(filepath)
    problemas = [p.texto() for p in resultado.problemas]
    matriz = GuruMatrix()
    for caminho in resultado.arquivos:
        ast = resultado.arvores.get(caminho)
        if ast is None:
            continue
        classificar(ast, caminho, matriz)  # os problemas ja vieram da verificacao
    if problemas:
        for texto in problemas:
            print(texto)
        print(f"gurudev matriz: {len(problemas)} problema(s); matriz nao gerada.")
        sys.exit(1)

    try:
        entradas, consulta = _consulta_da_matriz(matriz, opcoes)
    except ErroDeEixo as erro:
        print(f"gurudev matriz: {erro}")
        sys.exit(1)

    if "--json" in opcoes:
        dados = matriz.para_dict(entradas)
        dados["arquivo"] = filepath
        dados["consulta"] = consulta
        print(json.dumps(dados, ensure_ascii=False, indent=2))
        return

    print(f"GuruMatrix[i][j][k][t][l] — {filepath}")
    if consulta:
        print(f"Consulta: {consulta['tipo']} {consulta['valor']}")
    print()
    if entradas:
        print(matriz.tabela(entradas))
    else:
        print("(nenhuma entrada)")
    print()
    print(
        f"Entradas: {len(entradas)} | celulas ocupadas: {len(matriz.celulas)} | "
        f"sem coordenadas (fora da matriz): {len(matriz.sem_coordenadas)}"
    )
    print("Indices a partir de 1; '-' e coordenada ausente.")


def _consulta_da_matriz(matriz, opcoes):
    """(entradas, descricao da consulta) conforme --celula ou --plano."""
    from gurudev.gurumatrix import EIXOS, ErroDeEixo

    def valor(texto):
        texto = texto.strip()
        if texto in ("", "-"):
            return None
        return int(texto) if texto.isdigit() else texto

    if "--celula" in opcoes and "--plano" in opcoes:
        raise ErroDeEixo("use --celula ou --plano, nao os dois")
    if "--celula" in opcoes:
        partes = (opcoes["--celula"] or "").split(",")
        if len(partes) != 5:
            raise ErroDeEixo("--celula espera cinco valores: i,j,k,t,l ('-' e ausente)")
        fixos = {eixo: valor(parte) for eixo, parte in zip(EIXOS, partes)}
        return matriz.celula(**fixos), {"tipo": "celula", "valor": opcoes["--celula"]}
    if "--plano" in opcoes:
        fixos = {}
        for par in (opcoes["--plano"] or "").split(","):
            eixo, sinal, texto = par.partition("=")
            if not sinal or not eixo.strip():
                raise ErroDeEixo("--plano espera pares eixo=valor, como i=acao,k=7")
            fixos[eixo.strip()] = valor(texto)
        return matriz.plano(**fixos), {"tipo": "plano", "valor": opcoes["--plano"]}
    return matriz.entradas(), None


def _compilar(args):
    """gurudev compilar: gera o .gurub ao lado do fonte, sem executar."""
    opcoes, filepath, extras = _separar_argumentos(args, ("--saida", "--autoria"), ())
    if not (filepath and filepath.endswith(".guru")):
        _exigir_arquivo("compilar", filepath)  # encerra com a mensagem devida
    if extras:
        print(f"gurudev compilar: argumento inesperado '{extras[0]}'")
        sys.exit(1)
    saida = opcoes.get("--saida") or filepath[: -len(".guru")] + ".gurub"
    if "--saida" in opcoes and not str(saida).endswith(".gurub"):
        print("gurudev compilar: --saida espera um arquivo .gurub")
        sys.exit(1)
    autoria = opcoes.get("--autoria")
    if "--autoria" in opcoes and not autoria:
        print("gurudev compilar: --autoria espera um texto")
        sys.exit(1)

    from gurudev.compilador import compilar
    from gurudev.erros import GuruDevError
    from gurudev.gurub import gravar, invalidar
    from gurudev.verificacao import analisar_fonte

    def falhar():
        # O .gurub de uma compilacao anterior nao pode passar por atual.
        try:
            if invalidar(saida):
                print(f"gurudev compilar: '{saida}', de compilacao anterior, removido.")
        except GuruDevError:
            print(
                f"gurudev compilar: aviso: nao foi possivel remover '{saida}'. "
                "Ele ja existia, nao foi atualizado e esta DESATUALIZADO: "
                "nao o execute; confira e apague manualmente."
            )
        sys.exit(1)

    try:
        _exigir_arquivo("compilar", filepath)
        fonte = _ler_fonte(filepath)
    except SystemExit:
        falhar()
    ast, erros = analisar_fonte(fonte)
    if erros or ast is None:
        for erro in erros or [{}]:
            detalhe = erro.get("mensagem") or "falha no parsing"
            linha = erro.get("linha")
            if linha and f"linha {linha}" not in detalhe:
                detalhe += f" (linha {linha})"
            print(f"gurudev compilar: erro: {filepath}: {detalhe}")
        print("gurudev compilar: falha no parsing; nada foi gravado.")
        falhar()
    try:
        programa = compilar(ast, os.path.basename(filepath))
        programa.autoria = autoria
        dados = gravar(programa, saida)
    except RecursionError:
        print(f"gurudev compilar: erro: {filepath}: programa aninhado demais.")
        falhar()
    except GuruDevError as erro:
        texto = str(erro)
        if erro.linha and f"linha {erro.linha}" not in texto:
            texto += f" (linha {erro.linha})"
        print(f"gurudev compilar: erro: {filepath}: {texto}")
        print("gurudev compilar: nada foi gravado.")
        falhar()
    print(
        f"gurudev compilar: {saida} ({len(programa.blocos)} bloco(s), "
        f"{programa.total_de_instrucoes()} instrucao(oes), "
        f"{len(programa.constantes)} constante(s), {len(dados)} bytes)"
    )


def _executar(args):
    """gurudev executar: roda um .gurub na maquina virtual (GVM v0.1)."""
    opcoes, filepath, args_programa = _separar_argumentos(
        args,
        ("--max-recursao", "--raiz-arquivos", "--max-passos"),
        ("--sem-arquivos", "--rastro"),
    )
    _exigir_arquivo("executar", filepath, ".gurub")
    max_recursao = _inteiro_da_opcao(
        opcoes, "--max-recursao", MAX_RECURSAO_CLI, 1, 100000
    )
    permissoes = _permissoes_da_cli(opcoes)
    max_passos = _inteiro_da_opcao(opcoes, "--max-passos", None, 1, 10**15)

    from gurudev.erros import GuruDevError
    from gurudev.gurub import carregar
    from gurudev.gvm import GVM

    try:
        programa = carregar(filepath)
    except GuruDevError as erro:
        print(f"gurudev executar: {filepath}: {erro}")
        sys.exit(1)

    def executar(niveis):
        maquina = GVM(
            max_recursao=niveis,
            permissoes=permissoes,
            argumentos=args_programa,
            max_passos=max_passos,
        )
        try:
            maquina.executar(programa)
        except BrokenPipeError:
            return 0
        except Exception as e:
            _mostrar_erro(e)
            return 1
        if "--rastro" in opcoes:
            _mostrar_rastro(maquina)
        if maquina.codigo_saida is not None:
            return maquina.codigo_saida
        return 0

    try:
        codigo = _com_pilha(executar, max_recursao)
    except KeyboardInterrupt:
        print("gurudev: interrompido.")
        codigo = 130
    _encerrar(codigo)


def _mostrar_rastro(maquina):
    """Visitas a cada coordenada. So conta; nao mede significado."""
    print()
    print("Rastro da GuruMatrix (indices a partir de 1; '-' e ausente):")
    linhas = maquina.rastro()
    if not linhas:
        print("  (o programa nao tem blocos com coordenada)")
    for numero, texto, linha, visitas in linhas:
        print(f"  C{numero:04d} {texto} linha {linha}: {visitas} visita(s)")


def _check_file(args):
    """gurudev check: confere sintaxe e importacoes, sem executar nada."""
    opcoes, filepath, _ = _separar_argumentos(args, (), ())
    _exigir_arquivo("check", filepath)

    from gurudev.verificacao import verificar_arquivo

    resultado = verificar_arquivo(filepath)
    for problema in resultado.problemas:
        print(problema.texto())
    if resultado.problemas:
        print(
            f"gurudev check: {len(resultado.problemas)} problema(s) em "
            f"{len(resultado.arquivos)} arquivo(s)."
        )
        sys.exit(1)
    print(
        f"gurudev check: {filepath}: sem erros "
        f"({len(resultado.arquivos)} arquivo(s) conferido(s))."
    )


def _run_repl(args):
    from gurudev.repl import GuruDevRepl

    debug = "--debug" in args
    repl = GuruDevRepl(debug=debug)
    repl.run()
    _encerrar(repl.codigo_saida or 0)


def _run_tests():
    """Roda a suite do repositorio (pastas definidas em pyproject.toml)."""
    import importlib.util
    import subprocess

    # A suite nao vai no pacote instalado. Exigir os dois caminhos evita rodar,
    # por engano, uma pasta tests/ de outro projeto em site-packages.
    tem_suite = os.path.isfile(
        os.path.join(_repo_dir, "pyproject.toml")
    ) and os.path.isfile(os.path.join(_repo_dir, "tests", "test_interpreter.py"))
    if not tem_suite:
        print("gurudev test: disponivel apenas em uma copia do repositorio.")
        sys.exit(1)
    if importlib.util.find_spec("pytest") is None:
        print("gurudev test: pytest nao encontrado.")
        print('Instale com: pip install -e ".[dev]"')
        sys.exit(1)

    result = subprocess.run([sys.executable, "-m", "pytest"], cwd=_repo_dir)
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
