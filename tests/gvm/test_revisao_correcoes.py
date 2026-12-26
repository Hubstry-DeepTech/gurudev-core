"""Testes dedicados aos 7 itens da conferencia independente e fuzz de seguranca."""

from __future__ import annotations

import os
from pathlib import Path
import random
import re
import pytest

from gurudev.ast_nodes import DeclaracaoVariavel, Literal, Programa
from gurudev.comandos_gvm import cmd_compilar, cmd_executar
from gurudev.compilador import (
    BlocoCodigo,
    ErroCompilacao,
    Instrucao,
    ModuloGurub,
    calcular_sha256_corpo,
    compilar_arquivo,
    compilar_ast,
    compilar_codigo,
    escrever_gurub,
    serializar_gurub,
)
from gurudev.erros import GuruDevError
from gurudev.gurumatrix import COORDENADA_VAZIA
from gurudev.gvm import (
    GVM,
    ErroCarregamentoGurub,
    carregar_gurub,
    carregar_gurub_texto,
)
from gurudev.interpreter import Interpreter
from gurudev.nativas import Builtins
from gurudev.parser import parse

# Todos os separadores de linha reconhecidos por str.splitlines() em Python
SEPARADORES_UNICODE = (
    "\r",
    "\x0b",  # VT
    "\x0c",  # FF
    "\x1c",  # FS
    "\x1d",  # GS
    "\x1e",  # RS
    "\x85",  # NEL (U+0085)
    "\u2028",  # Line Separator
    "\u2029",  # Paragraph Separator
)


def _reassinar(texto: str) -> str:
    corpo, rodape = texto.split("[FOOTER]\n", 1)
    novo_hash = calcular_sha256_corpo(corpo)
    rodape_novo = re.sub(
        r"Checksum: SHA256-[0-9a-fA-F]{64}",
        f"Checksum: SHA256-{novo_hash}",
        rodape,
    )
    return corpo + "[FOOTER]\n" + rodape_novo


def _montar_gurub_com_bloco0(instrucoes: list[Instrucao], constantes=None) -> str:
    mod = ModuloGurub(
        versao="0.1.1",
        coordenadas=[COORDENADA_VAZIA],
        constantes=list(constantes or []),
        blocos=[
            BlocoCodigo(
                id_bloco=0, tipo="modulo", nome="<modulo>", instrucoes=instrucoes
            )
        ],
    )
    return serializar_gurub(mod)


# ============================================================
# ITEM 1: Separadores de linha Unicode (textos, nomes, autoria)
# ============================================================


class TestItem1SeparadoresUnicode:
    @pytest.mark.parametrize("sep", SEPARADORES_UNICODE)
    def test_ida_e_volta_em_texto_nome_e_autoria(self, tmp_path: Path, sep: str):
        texto_val = f"antes{sep}depois"
        chave_obj = f"chave{sep}nome"
        autoria_val = f"Autor{sep}Sobrenome"

        # 1. Texto literal em codigo GuruDev via \\uXXXX e via literal direto
        codigo_u = f'String s = "antes\\u{ord(sep):04x}depois";'
        mod_u = compilar_codigo(codigo_u, autoria=autoria_val)
        arq_u = tmp_path / f"sep_{ord(sep):04x}.gurub"
        escrever_gurub(mod_u, arq_u)
        carregado_u = carregar_gurub(arq_u)
        assert carregado_u.autoria == autoria_val
        res_u = GVM().executar(carregado_u)
        assert res_u.env.get("s") == texto_val

        # 2. Separadores Unicode tambem em nomes (variavel/funcao/bloco/chave) no IR
        bloco_fn = BlocoCodigo(
            id_bloco=1,
            tipo="funcao",
            nome=f"fn{sep}teste",
            instrucoes=[
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("RETURN", None, 1, 0),
            ],
        )
        bloco_mod = BlocoCodigo(
            id_bloco=0,
            tipo="modulo",
            nome="<modulo>",
            instrucoes=[
                Instrucao("LOAD", 0, 1, 0),
                Instrucao(
                    "DECL_VAR",
                    {
                        "nome": chave_obj,
                        "tipo": "String",
                        "constante": False,
                        "caso": None,
                        "tem_valor": True,
                        "literal_nulo": False,
                    },
                    1,
                    0,
                ),
                Instrucao("DECL_FUNC", {"bloco": 1, "caso": None}, 1, 0),
                Instrucao("HALT", None, 1, 0),
            ],
        )
        mod_ir = ModuloGurub(
            versao="0.1.1",
            coordenadas=[COORDENADA_VAZIA],
            constantes=[texto_val],
            blocos=[bloco_mod, bloco_fn],
            autoria=autoria_val,
        )
        arq_ir = tmp_path / f"ir_{ord(sep):04x}.gurub"
        escrever_gurub(mod_ir, arq_ir)
        carregado_ir = carregar_gurub(arq_ir)
        assert carregado_ir.autoria == autoria_val
        assert carregado_ir.blocos[1].nome == f"fn{sep}teste"
        res_ir = GVM().executar(carregado_ir)
        assert res_ir.env.get(chave_obj) == texto_val

    def test_string_com_u2028_u2029_u0085_literais_no_fonte(self, tmp_path: Path):
        codigo = 'String s = "a\u2028b\u2029c\u0085d\\ne\\r\\nf";'
        mod = compilar_codigo(codigo, autoria="A\u2028B\u2029C\u0085D")
        arq = tmp_path / "unicode.gurub"
        escrever_gurub(mod, arq)
        carregado = carregar_gurub(arq)
        assert carregado.autoria == "A\u2028B\u2029C\u0085D"
        res = GVM().executar(carregado)
        assert res.env.get("s") == "a\u2028b\u2029c\u0085d\ne\r\nf"


# ============================================================
# ITEM 2: Apenas digitos ASCII em todos os numeros do formato
# ============================================================


class TestItem2ApenasDigitosAscii:
    def _base(self) -> str:
        return serializar_gurub(
            compilar_codigo("Int x = 1; Float y = 1.5; se (x == 1) { x = 2; }")
        )

    @pytest.mark.parametrize(
        "antigo, novo",
        [
            ("int 1", "int \u00b2"),  # sobrescrito 2 (isdigit() == True)
            ("int 1", "int \u0663"),  # digito arabe 3 (isdigit() == True)
            ("int 1", "int -\u00b2"),
            ("float 1.5", "float \u00b2.5"),
            ("float 1.5", "float \u0663.5"),
            ("float 1.5", "float 1_000.5"),
            ("Coordinates: 1", "Coordinates: \u00b2"),
            ("Coordinates: 1", "Coordinates: \u0661"),
            ("C0000:", "C000\u0660:"),
            ("K0000:", "K000\u0660:"),
            ("BLOCK 0000:", "BLOCK 000\u0660:"),
            ("@L1 ", "@L\u0661 "),
            ("@C0000", "@C000\u0660"),
            ("LOAD K0000", "LOAD K000\u0660"),
        ],
    )
    def test_carregador_recusa_digitos_nao_ascii_sem_value_error(self, antigo, novo):
        base = self._base()
        assert antigo in base
        adulterado = _reassinar(base.replace(antigo, novo, 1))
        with pytest.raises(ErroCarregamentoGurub):
            carregar_gurub_texto(adulterado)

    def test_cmd_executar_recusa_max_recursao_nao_ascii(self, tmp_path: Path, capsys):
        arq = tmp_path / "x.gurub"
        escrever_gurub(compilar_codigo("Int x = 1;"), arq)
        assert cmd_executar(["--max-recursao", "\u00b2", str(arq)]) == 1
        assert "inteiro positivo" in capsys.readouterr().err


# ============================================================
# ITEM 3: Literal inteiro > 4300 digitos recusado na compilacao
# ============================================================


class TestItem3LiteralInteiroGrande:
    def test_literal_4301_digitos_no_fonte_gera_erro_compilacao_com_linha(self):
        grande = "9" * 4301
        codigo = f"Int a = 1;\nInt b = 2;\nInt gigante = {grande};\n"
        with pytest.raises(ErroCompilacao) as exc:
            compilar_codigo(codigo)
        msg = str(exc.value)
        assert "4300" in msg
        assert "linha 3" in msg

    def test_literal_4301_digitos_na_ast_gera_erro_compilacao_com_linha(self):
        ast = Programa(
            elementos=[
                DeclaracaoVariavel(
                    tipo="Int",
                    nome="g",
                    valor=Literal(valor=10**4300, tipo="int", lineno=11),
                    lineno=11,
                )
            ],
            lineno=1,
        )
        with pytest.raises(ErroCompilacao, match=r"4300.*linha 11"):
            compilar_ast(ast)

    def test_literal_4300_digitos_exatos_e_aceito_e_carrega(self):
        exato = "9" * 4300
        mod = compilar_codigo(f"Int x = {exato};")
        texto = serializar_gurub(mod)
        carregado = carregar_gurub_texto(texto)
        res = GVM().executar(carregado)
        assert res.env.get("x") == 10**4300 - 1


# ============================================================
# ITEM 4: Limite de recursao lido dinamicamente do interpretador
# ============================================================


class TestItem4LimiteRecursaoDinamico:
    def test_gvm_le_limite_dinamicamente_do_interpretador(self, monkeypatch):
        codigo = """
        funcao f(Int n) -> Int {
            se (n <= 0) { return 0; }
            return f(n - 1);
        }
        Int r = f(98);
        """
        ast = parse(codigo, debug=False)
        mod = compilar_codigo(codigo)

        # Se Interpreter.MAX_RECURSAO mudar apos import, GVM acompanha sem numero fixo
        monkeypatch.setattr(Interpreter, "MAX_RECURSAO", 98)
        assert GVM.MAX_RECURSAO == 98
        assert GVM().max_recursao == 98

        with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
            Interpreter().interpretar(ast)
        with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
            GVM().executar(mod)

        # Instancia ja criada sem limite explicito tambem acompanha alteracao dinamica
        vm_padrao = GVM()
        monkeypatch.setattr(Interpreter, "MAX_RECURSAO", 100)
        assert vm_padrao.max_recursao == 100
        assert Interpreter().interpretar(ast).env.get("r") == 0
        assert vm_padrao.executar(mod).env.get("r") == 0


# ============================================================
# ITEM 5: Validacao de pilha/escopos/iteradores + "bytecode inválido"
# ============================================================


class TestItem5ValidacaoFluxoEBytecodeInvalido:
    def test_carregador_recusa_pilha_escopos_iteradores_e_caminhos_invalidos(self):
        casos = [
            # Subfluxo de pilha (POP em pilha vazia)
            [Instrucao("POP", None, 1, 0), Instrucao("HALT", None, 1, 0)],
            # Subfluxo em BINARY_OP com apenas 1 elemento
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("BINARY_OP", "+", 1, 0),
                Instrucao("HALT", None, 1, 0),
            ],
            # EXIT_SCOPE sem ENTER_SCOPE
            [Instrucao("EXIT_SCOPE", None, 1, 0), Instrucao("HALT", None, 1, 0)],
            # HALT com escopo ainda aberto
            [Instrucao("ENTER_SCOPE", None, 1, 0), Instrucao("HALT", None, 1, 0)],
            # ITER_POP sem ITER_INIT
            [Instrucao("ITER_POP", None, 1, 0), Instrucao("HALT", None, 1, 0)],
            # ITER_NEXT sem ITER_INIT
            [Instrucao("ITER_NEXT", 1, 1, 0), Instrucao("HALT", None, 1, 0)],
            # Caminho que cai fora do fim do bloco sem HALT/RETURN
            [Instrucao("LOAD", 0, 1, 0), Instrucao("POP", None, 1, 0)],
            # Convergencia com altura de pilha diferente
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("JUMP_IF_FALSE", 3, 1, 0),
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("HALT", None, 1, 0),
            ],
            # Laco com crescimento infinito da pilha
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("JUMP", 0, 1, 0),
            ],
            # ITER_INIT com HALT sem fechar iterador
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("ITER_INIT", None, 1, 0),
                Instrucao("HALT", None, 1, 0),
            ],
            # CALL com argc maior que altura da pilha
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("CALL", {"argc": 2, "caso": None}, 1, 0),
                Instrucao("POP", None, 1, 0),
                Instrucao("HALT", None, 1, 0),
            ],
            # HALT com valor sobrando na pilha
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("HALT", None, 1, 0),
            ],
        ]
        for instrs in casos:
            gurub = _montar_gurub_com_bloco0(instrs, constantes=[1])
            with pytest.raises(ErroCarregamentoGurub, match="bytecode inválido"):
                carregar_gurub_texto(gurub)

        # HALT em bloco de funcao e RETURN vazando valor extra na pilha
        for fn_instrs in (
            [Instrucao("HALT", None, 1, 0)],
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("RETURN", None, 1, 0),
            ],
        ):
            mod_fn = ModuloGurub(
                versao="0.1.1",
                coordenadas=[COORDENADA_VAZIA],
                constantes=[1],
                blocos=[
                    BlocoCodigo(
                        id_bloco=0,
                        tipo="modulo",
                        nome="<modulo>",
                        instrucoes=[Instrucao("HALT", None, 1, 0)],
                    ),
                    BlocoCodigo(
                        id_bloco=1,
                        tipo="funcao",
                        nome="f",
                        instrucoes=fn_instrs,
                    ),
                ],
            )
            with pytest.raises(ErroCarregamentoGurub, match="bytecode inválido"):
                carregar_gurub_texto(serializar_gurub(mod_fn))

    def test_execucao_com_modulo_invalido_direto_diz_bytecode_invalido(self):
        # 1. Subfluxo em modulo montado diretamente (sem passar pelo carregador)
        mod_pop = ModuloGurub(
            versao="0.1.1",
            coordenadas=[COORDENADA_VAZIA],
            constantes=[],
            blocos=[
                BlocoCodigo(
                    id_bloco=0,
                    tipo="modulo",
                    nome="<modulo>",
                    instrucoes=[Instrucao("POP", None, 1, 0)],
                )
            ],
        )
        with pytest.raises(GuruDevError) as exc1:
            GVM().executar(mod_pop)
        assert "bytecode inválido" in str(exc1.value)
        assert "pop from empty list" not in str(exc1.value)

        # 2. CALL em constante inteira (pilha valida na carga, erro na execucao)
        gurub_call = _montar_gurub_com_bloco0(
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("CALL", {"argc": 0, "caso": None}, 1, 0),
                Instrucao("POP", None, 1, 0),
                Instrucao("HALT", None, 1, 0),
            ],
            constantes=[42],
        )
        mod_call = carregar_gurub_texto(gurub_call)
        with pytest.raises(GuruDevError) as exc2:
            GVM().executar(mod_call)
        assert "bytecode inválido" in str(exc2.value)
        assert "AttributeError" not in str(exc2.value)

        # 3. STORE_INDEX em inteiro sem CHECK_INDEX_WRITE
        gurub_idx = _montar_gurub_com_bloco0(
            [
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("LOAD", 0, 1, 0),
                Instrucao("STORE_INDEX", None, 1, 0),
                Instrucao("HALT", None, 1, 0),
            ],
            constantes=[1],
        )
        mod_idx = carregar_gurub_texto(gurub_idx)
        with pytest.raises(GuruDevError) as exc3:
            GVM().executar(mod_idx)
        assert "bytecode inválido" in str(exc3.value)
        assert "does not support item assignment" not in str(exc3.value)

    def test_fuzz_gurub_adulterado_com_sha256_recalculado_semente_fixa(self):
        """Fuzz deterministico: nenhum travamento, excecao crua ou execucao Python."""
        rng = random.Random(20261226)
        base_codigo = """
        funcao soma(Int a, Int b = 3) -> Int {
            se (a > 0) { return a + b; }
            return b;
        }
        Array xs = [1, 2, 3];
        Int total = 0;
        para (Int x : xs) { total = total + soma(x); }
        """
        base_texto = serializar_gurub(compilar_codigo(base_codigo))
        assert carregar_gurub_texto(base_texto) is not None

        mutacoes_op = [
            "POP",
            "EXIT_SCOPE",
            "ITER_POP",
            "HALT",
            "RETURN",
            "STORE_INDEX",
            "BINARY_OP",
            "CALL",
            "UNKNOWN_OP",
        ]

        for _ in range(150):
            corpo, rodape = base_texto.split("[FOOTER]\n", 1)
            linhas = corpo.split("\n")
            modo = rng.randrange(7)
            if modo == 0 and len(linhas) > 5:
                # Remove linha aleatoria do corpo
                idx = rng.randrange(len(linhas))
                del linhas[idx]
            elif modo == 1:
                # Troca um numero por digito nao-ASCII ou grande
                corpo_tmp = "\n".join(linhas)
                alvo = rng.choice(["0000", "0001", "int 1", "int 2", "int 3"])
                rep = rng.choice(
                    ["\u00b2\u00b2\u00b2\u00b2", "9999", "int \u00b2", "float NaN"]
                )
                linhas = corpo_tmp.replace(alvo, rep, 1).split("\n")
            elif modo == 2:
                # Duplica linha de instrucao para desequilibrar pilha/escopo
                candidatos = [i for i, ln in enumerate(linhas) if ln.startswith("  ")]
                if candidatos:
                    pos = rng.choice(candidatos)
                    linhas.insert(pos, linhas[pos])
            elif modo == 3:
                # Injeta instrucao invalida em um bloco mantendo PC sequencial
                candidatos = [i for i, ln in enumerate(linhas) if ln.startswith("  ")]
                if candidatos:
                    pos = rng.choice(candidatos)
                    op = rng.choice(mutacoes_op)
                    linhas[pos] = re.sub(
                        r"^  ([0-9]{4}): [A-Z0-9_]+(?: .+)? (@L[0-9]+ @C[0-9]{4})$",
                        rf"  \1: {op} \2",
                        linhas[pos],
                    )
            elif modo == 4:
                # Altera destino de salto
                candidatos = [
                    i
                    for i, ln in enumerate(linhas)
                    if any(
                        tok in ln
                        for tok in (
                            "JUMP ",
                            "JUMP_IF_FALSE ",
                            "JUMP_IF_TRUE ",
                            "ITER_NEXT ",
                        )
                    )
                ]
                if candidatos:
                    pos = rng.choice(candidatos)
                    novo_alvo = f"{rng.choice([0, 1, 2, 5, 9999]):04d}"
                    linhas[pos] = re.sub(
                        r" [0-9]{4} @L", f" {novo_alvo} @L", linhas[pos]
                    )
            elif modo == 5:
                # Troca campo JSON por tipo inesperado
                corpo_tmp = "\n".join(linhas)
                linhas = corpo_tmp.replace(
                    '"tem_valor":true', '"tem_valor":false', 1
                ).split("\n")
            else:
                # Injeta payload Python no rodape/constante
                corpo_tmp = "\n".join(linhas)
                linhas = corpo_tmp.replace(
                    "int 1", "str \"__import__('os').system('echo pwn')\"", 1
                ).split("\n")

            adulterado = _reassinar("\n".join(linhas) + "[FOOTER]\n" + rodape)
            try:
                mod = carregar_gurub_texto(adulterado)
            except ErroCarregamentoGurub:
                continue
            # Mutante estruturalmente valido ainda executa de forma limitada e segura
            try:
                GVM(max_instrucoes=20_000, max_recursao=50).executar(mod)
            except GuruDevError as exc:
                # Nunca vaza mensagens cruas do Python
                msg = str(exc)
                assert "pop from empty list" not in msg
                assert "list index out of range" not in msg
                assert "Traceback" not in msg


# ============================================================
# ITEM 6: Opcoes da GVM antes do .gurub; tudo depois vai ao programa
# ============================================================


class TestItem6OrdemArgumentosExecutar:
    def test_tudo_apos_gurub_vai_ao_programa_inclusive_flags_gvm(
        self, tmp_path: Path, monkeypatch, capsys
    ):
        original = Builtins.registro

        def registro_com_args(argumentos=None):
            t = original()
            t["argumentos"] = lambda: list(argumentos or [])
            return t

        monkeypatch.setattr(Builtins, "registro", staticmethod(registro_com_args))

        fonte = tmp_path / "eco.guru"
        fonte.write_text("escrever(argumentos());\n", encoding="utf-8")
        assert cmd_compilar([str(fonte)]) == 0
        capsys.readouterr()

        gurub = tmp_path / "eco.gurub"
        # Flags depois do .gurub pertencem ao programa (nao ativam --rastro nem --help)
        args_prog = ["--rastro", "-h", "--help", "--max-recursao", "5", "--", "-x"]
        rc = cmd_executar([str(gurub), *args_prog])
        assert rc == 0
        cap = capsys.readouterr()
        assert cap.out.strip() == repr(args_prog)
        assert "[GVM]" not in cap.err
        assert "Uso:" not in cap.out

        # Opcoes da GVM antes do .gurub funcionam normalmente
        rc2 = cmd_executar(
            ["--rastro", "--max-recursao", "50", str(gurub), "-a", "--b"]
        )
        assert rc2 == 0
        cap2 = capsys.readouterr()
        assert cap2.out.strip() == "['-a', '--b']"
        assert "[GVM]" in cap2.err


# ============================================================
# ITEM 7: Apagar .gurub obsoleto na falha e gravacao atomica
# ============================================================


class TestItem7LimpezaObsoletoEGravacaoAtomica:
    def test_falha_na_compilacao_apaga_so_o_destino_obsoleto(self, tmp_path: Path):
        fonte = tmp_path / "prog.guru"
        vizinho = tmp_path / "outro.gurub"
        vizinho.write_text("nao tocar", encoding="utf-8")

        fonte.write_text("Int x = 1;\n", encoding="utf-8")
        destino, _ = compilar_arquivo(fonte)
        assert destino.is_file()

        # Agora o fonte passa a ter erro de compilacao
        fonte.write_text("NOM classe Invalida { Int x; }\n", encoding="utf-8")
        with pytest.raises(ErroCompilacao, match="não suportado"):
            compilar_arquivo(fonte)

        assert not destino.exists()
        assert fonte.is_file()
        assert vizinho.read_text(encoding="utf-8") == "nao tocar"

    def test_cmd_compilar_apaga_destino_obsoleto_e_nao_deixa_temporario(
        self, tmp_path: Path, capsys
    ):
        fonte = tmp_path / "a.guru"
        fonte.write_text("Int x = 1;\n", encoding="utf-8")
        assert cmd_compilar([str(fonte)]) == 0
        gurub = tmp_path / "a.gurub"
        assert gurub.is_file()
        capsys.readouterr()

        fonte.write_text("Int x = ;\n", encoding="utf-8")
        assert cmd_compilar([str(fonte)]) == 1
        assert not gurub.exists()
        assert fonte.is_file()
        assert not list(tmp_path.glob("*.tmp"))

    def test_gravacao_atomica_usa_os_replace_e_limpa_tmp_em_falha(
        self, tmp_path: Path, monkeypatch
    ):
        mod = compilar_codigo("Int x = 42;")
        destino = tmp_path / "atomico.gurub"
        destino.write_text("versao anterior", encoding="utf-8")

        chamadas = []
        orig_replace = os.replace

        def replace_espiado(src, dst):
            chamadas.append((Path(src), Path(dst)))
            return orig_replace(src, dst)

        monkeypatch.setattr(os, "replace", replace_espiado)
        escrever_gurub(mod, destino)
        assert len(chamadas) == 1
        assert chamadas[0][1] == destino
        assert chamadas[0][0].parent == destino.parent
        assert not list(tmp_path.glob("*.tmp"))

        # Se os.replace falhar, o arquivo anterior permanece intacto e o .tmp e removido
        conteudo_bom = destino.read_text(encoding="utf-8")

        def replace_falha(src, dst):
            raise OSError("falha simulada")

        monkeypatch.setattr(os, "replace", replace_falha)
        with pytest.raises(OSError, match="falha simulada"):
            escrever_gurub(mod, destino)
        assert destino.read_text(encoding="utf-8") == conteudo_bom
        assert not list(tmp_path.glob("*.tmp"))
