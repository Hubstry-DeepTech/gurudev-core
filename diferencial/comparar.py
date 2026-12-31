#!/usr/bin/env python3
"""
Teste diferencial: interpretador (gabarito) x maquina virtual (GVM v0.1).

Cada programa do corpus roda nos dois e compara:

    saida do programa, saida de erro, erro (mensagem e linha) e codigo de
    saida.

Veredito de cada programa:

    igual            os dois se comportaram do mesmo jeito
    divergente       houve diferenca (defeito a corrigir)
    nao_suportado    o compilador recusou o programa, com o motivo
    sem_veredito     os dois passaram do tempo limite (laco sem fim)

Texto que nao e programa (erro de sintaxe) fica fora da conta.

O corpus: exemplos (examples/), programas de uso geral com argumentos e
dados, programas do corpus de tests (tests/fuzz_regressoes) e os textos de
programa escritos dentro dos arquivos de teste (tests/*.py).

Na GVM, o programa passa pelo caminho completo: compilar, gravar em .gurub
(bytes), carregar validando e executar.

Uso:
    python diferencial/comparar.py              resumo
    python diferencial/comparar.py --json r.json
    python diferencial/comparar.py --divergentes
"""

import ast as _ast
import contextlib
import ctypes
import glob
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import threading

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from gurudev import Permissoes  # noqa: E402
from gurudev.compilador import compilar  # noqa: E402
from gurudev.erros import GuruDevError  # noqa: E402
from gurudev.gurub import desserializar, serializar  # noqa: E402
from gurudev.gvm import GVM  # noqa: E402
from gurudev.interpreter import Interpreter  # noqa: E402
from gurudev.parser import parse_com_erros  # noqa: E402

TEMPO_LIMITE = 2.0  # segundos por execucao
SAIDA_LIMITE = 200_000  # caracteres por execucao

# Programas de uso geral: argumentos e pasta de dados de cada execucao.
USO_GERAL = os.path.join("examples", "uso_geral")
ARGUMENTOS = {
    "contar.guru": [
        ["dados/poema.txt"],
        ["--top", "2", "dados/poema.txt", "dados/curto.txt"],
        ["--saida", "contagem.txt", "--top", "5", "dados/poema.txt"],
        ["--top"],
        ["--top", "x", "dados/poema.txt"],
        ["nao_existe.txt"],
        [],
    ],
    "csv_vendas.guru": [
        ["dados/vendas.csv", "totais.csv"],
        ["dados/vendas.csv", "totais.csv", "produto"],
        ["dados/vendas.csv", "totais.csv", "coluna_que_nao_ha"],
        ["nao_existe.csv", "totais.csv"],
        [],
    ],
    "json_pedidos.guru": [
        ["dados/pedidos.json", "resumo.json"],
        ["nao_existe.json", "s.json"],
        ["dados/vendas.csv", "s.json"],
        [],
    ],
    "algoritmos.guru": [[], ["5", "3", "9", "1"], ["3", "abc"], ["8"]],
    os.path.join("estoque", "principal.guru"): [[], ["estoque.txt"]],
}


class _Interrompido(BaseException):
    """Tempo ou saida acima do limite; nao e capturado pelo programa."""


class _Saida(io.StringIO):
    def write(self, texto):
        if self.tell() + len(texto) > SAIDA_LIMITE:
            super().write(texto[: SAIDA_LIMITE - self.tell()])
            raise _Interrompido("saida")
        return super().write(texto)


class Caso:
    def __init__(
        self, origem, grupo, codigo, args=(), dados=None, arquivo=None, entrada=""
    ):
        self.origem = origem
        self.grupo = grupo
        self.codigo = codigo
        self.args = list(args)
        self.dados = dados  # pasta copiada para a pasta de trabalho
        self.arquivo = arquivo  # caminho real, para importacoes relativas
        self.entrada = entrada  # texto entregue como entrada padrao


# ------------------------------------------------------------------ corpus


def _ler(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return f.read()


def _textos_de_python(caminho):
    try:
        arvore = _ast.parse(_ler(caminho))
    except (SyntaxError, UnicodeDecodeError, ValueError):
        return []
    achados = []
    for no in _ast.walk(arvore):
        if isinstance(no, _ast.Constant) and isinstance(no.value, str):
            if len(no.value) >= 15:
                achados.append(no.value)
    return achados


def coletar(repo=REPO):
    """Lista de Caso, sem repeticao de programa dentro do mesmo grupo."""
    casos = []

    def rel(caminho):
        return os.path.relpath(caminho, repo).replace(os.sep, "/")

    for arq in sorted(glob.glob(os.path.join(repo, "examples", "*.guru"))):
        casos.append(Caso(rel(arq), "exemplos", _ler(arq), arquivo=arq))
    pasta_uso = os.path.join(repo, USO_GERAL)
    for nome, execucoes in ARGUMENTOS.items():
        arq = os.path.join(pasta_uso, nome)
        for numero, args in enumerate(execucoes, 1):
            casos.append(
                Caso(
                    f"{rel(arq)} [{numero}]",
                    "uso_geral",
                    _ler(arq),
                    args,
                    os.path.join(pasta_uso, "dados"),
                    arq,
                )
            )
    for arq in sorted(glob.glob(os.path.join(pasta_uso, "estoque", "*.guru"))):
        if not arq.endswith("principal.guru"):
            casos.append(Caso(rel(arq), "uso_geral", _ler(arq), arquivo=arq))
    for sub, grupo in (("casos", "tests_regressao"), ("conformidade", "tests_conf")):
        padrao = os.path.join(repo, "tests", "fuzz_regressoes", sub, "*.guru")
        for arq in sorted(glob.glob(padrao)):
            casos.append(Caso(rel(arq), grupo, _ler(arq), arquivo=arq))
    vistos = set()
    for arq in sorted(glob.glob(os.path.join(repo, "tests", "*.py"))):
        for numero, texto in enumerate(_textos_de_python(arq)):
            marca = hashlib.sha256(texto.encode("utf-8", "replace")).hexdigest()
            if marca in vistos:
                continue
            vistos.add(marca)
            casos.append(Caso(f"{rel(arq)}#{numero}", "tests_textos", texto))
    return casos


# ------------------------------------------------------------------ execucao


@contextlib.contextmanager
def _limite_de_tempo(segundos):
    """Interrompe o trecho depois de `segundos`, em qualquer sistema.

    Um temporizador pede ao CPython que levante _Interrompido na linha de
    execucao principal; vale para lacos em Python, que e o caso aqui.
    """
    alvo = threading.get_ident()
    pedir = ctypes.pythonapi.PyThreadState_SetAsyncExc

    def estourou():
        pedir(ctypes.c_ulong(alvo), ctypes.py_object(_Interrompido))

    relogio = threading.Timer(segundos, estourou)
    relogio.daemon = True
    relogio.start()
    try:
        yield
    except _Interrompido:
        raise _Interrompido("tempo") from None
    finally:
        relogio.cancel()
        relogio.join()
        pedir(ctypes.c_ulong(alvo), None)  # desfaz pedido ainda nao entregue


def _executar(funcao, caso):
    """(estado, saida, codigo de saida, mensagem, linha, saida de erro).

    A execucao acontece numa pasta temporaria propria, com os dados do caso
    copiados; o programa so alcanca arquivos dentro dela. A entrada padrao e
    o texto do caso (vazio, se ele nao trouxer nenhum).
    """
    pasta = os.path.realpath(tempfile.mkdtemp(prefix="gurudev-dif-"))
    origem = os.getcwd()
    saida = _Saida()
    erros = _Saida()
    entrada = sys.stdin
    try:
        if caso.dados:
            shutil.copytree(caso.dados, os.path.join(pasta, "dados"))
        os.chdir(pasta)
        sys.stdin = io.StringIO(caso.entrada)
        permissoes = Permissoes.todas(raiz=pasta)
        if caso.arquivo:  # importacoes partem da pasta do arquivo de verdade
            permissoes = Permissoes(ler=True, gravar=True, importar=True)
        try:
            with (
                contextlib.redirect_stdout(saida),
                contextlib.redirect_stderr(erros),
                _limite_de_tempo(TEMPO_LIMITE),
            ):
                maquina = funcao(permissoes)
            return (
                "ok",
                saida.getvalue(),
                maquina.codigo_saida,
                None,
                None,
                erros.getvalue(),
            )
        except _Interrompido as limite:
            motivo = limite.args[0] if limite.args else "tempo"
            return (f"limite:{motivo}", "", None, None, None, "")
        except GuruDevError as erro:
            return (
                "erro",
                saida.getvalue(),
                None,
                str(erro),
                erro.linha,
                erros.getvalue(),
            )
        except Exception as cru:  # excecao do Python que escapou
            return (
                "interno",
                saida.getvalue(),
                None,
                type(cru).__name__,
                None,
                erros.getvalue(),
            )
    finally:
        sys.stdin = entrada
        os.chdir(origem)
        shutil.rmtree(pasta, ignore_errors=True)


def _motivo(erro):
    """Motivo curto da recusa do compilador, sem a linha."""
    texto = str(erro).split(" (linha ")[0]
    if "fora do eixo" in texto:
        return "coordenada fora dos eixos da GuruMatrix"
    for trecho, motivo in (
        ("classe ", "classe"),
        ("importar ", "importar"),
        ("tentar/capturar ", "tentar/capturar"),
        ("bloco de compensacao", "compensacao (COMPENSATE reservado)"),
        ("paralelo", "paralelo (PARALLELIZE reservado)"),
        ("subescrita", "subescrita em outra linguagem"),
        ("super ", "super"),
    ):
        if texto.startswith(trecho):
            return motivo
    return texto


def comparar(caso):
    """dict com o veredito do caso."""
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        try:
            arvore, erros = parse_com_erros(caso.codigo)
        except Exception:
            arvore, erros = None, [{}]
    if erros or arvore is None:
        return {"origem": caso.origem, "grupo": caso.grupo, "veredito": "sintaxe"}
    nome = caso.arquivo or "programa.guru"

    def no_interpretador(permissoes):
        interp = Interpreter(permissoes=permissoes, argumentos=caso.args)
        interp.definir_arquivo_principal(nome)
        return interp.interpretar(arvore)

    resultado = {"origem": caso.origem, "grupo": caso.grupo}
    try:
        programa = desserializar(serializar(compilar(arvore, nome)))
    except GuruDevError as erro:
        resultado.update(veredito="nao_suportado", motivo=_motivo(erro))
        return resultado

    def na_gvm(permissoes):
        return GVM(permissoes=permissoes, argumentos=caso.args).executar(programa)

    gabarito = _executar(no_interpretador, caso)
    obtido = _executar(na_gvm, caso)
    limites = gabarito[0].startswith("limite"), obtido[0].startswith("limite")
    if all(limites):
        veredito = "sem_veredito"
    elif gabarito == obtido:
        veredito = "igual"
    else:
        veredito = "divergente"
        resultado.update(interpretador=gabarito, gvm=obtido)
    resultado.update(veredito=veredito, estado=gabarito[0])
    return resultado


def rodar(casos=None):
    """Compara todos os casos; devolve (resultados, resumo)."""
    casos = coletar() if casos is None else casos
    resultados = [comparar(caso) for caso in casos]
    resumo = {"total": 0, "por_grupo": {}, "motivos": {}}
    for chave in ("igual", "divergente", "nao_suportado", "sem_veredito", "sintaxe"):
        resumo[chave] = 0
    for r in resultados:
        veredito = r["veredito"]
        resumo[veredito] += 1
        if veredito == "sintaxe":
            continue
        resumo["total"] += 1
        grupo = resumo["por_grupo"].setdefault(
            r["grupo"],
            {"igual": 0, "divergente": 0, "nao_suportado": 0, "sem_veredito": 0},
        )
        grupo[veredito] += 1
        if veredito == "nao_suportado":
            resumo["motivos"][r["motivo"]] = resumo["motivos"].get(r["motivo"], 0) + 1
    iguais = [r for r in resultados if r["veredito"] == "igual"]
    resumo["iguais_com_sucesso"] = sum(1 for r in iguais if r["estado"] == "ok")
    resumo["iguais_com_erro"] = sum(1 for r in iguais if r["estado"] == "erro")
    return resultados, resumo


def tabela(resumo):
    linhas = [
        "Teste diferencial: interpretador (gabarito) x GVM v0.1",
        "",
        f"{'grupo':<18}{'iguais':>8}{'diverg.':>9}{'nao sup.':>10}{'s/ vered.':>11}",
    ]
    for grupo in sorted(resumo["por_grupo"]):
        g = resumo["por_grupo"][grupo]
        linhas.append(
            f"{grupo:<18}{g['igual']:>8}{g['divergente']:>9}"
            f"{g['nao_suportado']:>10}{g['sem_veredito']:>11}"
        )
    linhas.append(
        f"{'TOTAL':<18}{resumo['igual']:>8}{resumo['divergente']:>9}"
        f"{resumo['nao_suportado']:>10}{resumo['sem_veredito']:>11}"
    )
    linhas.append("")
    linhas.append(
        f"Programas comparados: {resumo['total']} "
        f"(textos que nao sao programa, fora da conta: {resumo['sintaxe']})"
    )
    linhas.append(
        f"Iguais: {resumo['igual']} = {resumo['iguais_com_sucesso']} com sucesso + "
        f"{resumo['iguais_com_erro']} com o mesmo erro e a mesma linha"
    )
    if resumo["motivos"]:
        linhas.append("Nao suportados, por motivo:")
        for motivo, n in sorted(resumo["motivos"].items(), key=lambda p: -p[1]):
            linhas.append(f"  {n:>5}  {motivo}")
    return "\n".join(linhas)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    resultados, resumo = rodar()
    print(tabela(resumo))
    if "--divergentes" in argv or resumo["divergente"]:
        for r in resultados:
            if r["veredito"] == "divergente":
                print(f"\nDIVERGENTE {r['origem']}")
                print(f"  interpretador: {r['interpretador']!r}"[:1500])
                print(f"  gvm:           {r['gvm']!r}"[:1500])
    if "--json" in argv:
        destino = argv[argv.index("--json") + 1]
        with open(destino, "w", encoding="utf-8") as f:
            json.dump({"resumo": resumo, "resultados": resultados}, f, indent=1)
    return 1 if resumo["divergente"] else 0


if __name__ == "__main__":
    sys.exit(main())
