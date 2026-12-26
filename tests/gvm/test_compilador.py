"""Testes unitarios da Etapa B — Compilador e formato .gurub."""

from dataclasses import dataclass
import hashlib
from pathlib import Path
import pytest

from gurudev.ast_nodes import Node, Programa
from gurudev.compilador import (
    OPCODES_VALIDOS,
    ErroCompilacao,
    calcular_sha256_corpo,
    caminho_gurub_padrao,
    compilar_arquivo,
    compilar_ast,
    compilar_codigo,
    serializar_gurub,
)
from gurudev.gurumatrix import ErroGuruMatrix


@dataclass
class Importar(Node):
    modulo: str = ""


@dataclass
class NoInventado(Node):
    dado: int = 0


class TestCompilacaoConstrucoesSuportadas:
    def test_literais_nao_colidem_no_pool_de_constantes(self):
        codigo = """
        Int a = 1;
        Float b = 1.0;
        Bool c = verdadeiro;
        Int d = 0;
        Bool e = falso;
        String s = "texto\\ncom escape";
        Object n = nulo;
        """
        mod = compilar_codigo(codigo)
        tipos_e_valores = [(type(v), v) for v in mod.constantes]
        assert (int, 1) in tipos_e_valores
        assert (float, 1.0) in tipos_e_valores
        assert (bool, True) in tipos_e_valores
        assert (int, 0) in tipos_e_valores
        assert (bool, False) in tipos_e_valores
        assert (str, "texto\ncom escape") in tipos_e_valores
        assert (type(None), None) in tipos_e_valores

    def test_curto_circuito_emite_saltos_condicionais_e_to_bool(self):
        mod = compilar_codigo(
            "Bool a = falso && (1 / 0 == 0); Bool b = verdadeiro || (1 / 0 == 0);"
        )
        ops = [i.opcode for i in mod.blocos[0].instrucoes]
        assert "JUMP_IF_FALSE" in ops
        assert "JUMP_IF_TRUE" in ops
        assert ops.count("TO_BOOL") == 2

    def test_controle_de_fluxo_e_lacos_geram_saltos_validos(self):
        codigo = """
        Int s = 0;
        se (s == 0) {
            s = 1;
        } senao_se (s == 1) {
            s = 2;
        } senao {
            s = 3;
        }
        enquanto (s < 5) {
            s = s + 1;
            se (s == 3) { continua; }
            se (s == 4) { quebra; }
        }
        para (Int i = 0; i < 3; i = i + 1) {
            s = s + i;
        }
        Array xs = [10, 20, 30];
        para (Int x : xs) {
            se (x == 20) { quebra; }
        }
        """
        mod = compilar_codigo(codigo)
        bloco = mod.blocos[0]
        assert bloco.instrucoes[-1].opcode == "HALT"
        for instr in bloco.instrucoes:
            assert instr.opcode in OPCODES_VALIDOS
            assert instr.linha >= 0
            assert 0 <= instr.coordenada_id < len(mod.coordenadas)
            if instr.opcode in ("JUMP", "JUMP_IF_FALSE", "JUMP_IF_TRUE", "ITER_NEXT"):
                assert 0 <= instr.operando < len(bloco.instrucoes)

    def test_funcoes_parametros_padrao_e_fechamento(self):
        codigo = """
        NOM funcao somador(Int base, Int extra = 10) -> Int {
            funcao soma(Int x) -> Int {
                return x + base + extra;
            }
            return soma(5);
        }
        Int r = somador(1);
        """
        mod = compilar_codigo(codigo)
        tipos = [b.tipo for b in mod.blocos]
        assert tipos[0] == "modulo"
        assert "padrao" in tipos
        assert tipos.count("funcao") == 2
        fn_somador = [b for b in mod.blocos if b.nome == "somador"][0]
        assert fn_somador.tipo_retorno == "Int"
        assert fn_somador.caso_gramatical == "NOM"
        assert fn_somador.parametros[0].padrao_bloco is None
        assert fn_somador.parametros[1].padrao_bloco is not None

    def test_listas_objetos_indices_constante_e_metodos(self):
        codigo = """
        constante Array a = [1, 2, 3];
        Object o = {"k": 10};
        o["k"] = o.k + a[0];
        o.outro = "oi".maiusculo();
        escrever(o.chaves());
        """
        mod = compilar_codigo(codigo)
        ops = [i.opcode for i in mod.blocos[0].instrucoes]
        assert "BUILD_ARRAY" in ops
        assert "BUILD_OBJECT" in ops
        assert "LOAD_INDEX" in ops
        assert "STORE_INDEX" in ops
        assert "STORE_PROP" in ops
        assert "CALL_METHOD" in ops

    def test_cada_instrucao_guarda_linha_e_coordenada_5d(self):
        codigo = """
[bloco]
  [sobrescrita]
    [nivel="ontologico"]
    [clave="ciencia"]
    [ont="acao"]
  [/sobrescrita]
  ¡codigo!
    Int x = 10;
    Int y = x + 5;
  !/codigo!
[/bloco]
"""
        mod = compilar_codigo(codigo)
        bloco = mod.blocos[0]
        # Instrucoes do bloco devem ter linha > 0 e coordenada (9, 2, 7, None, None)
        instrs_codigo = [i for i in bloco.instrucoes if i.opcode != "HALT"]
        assert len(instrs_codigo) >= 4
        for instr in instrs_codigo:
            assert instr.linha > 0
            coord = mod.coordenada_da_instrucao(instr)
            assert coord.ontologia == 9
            assert coord.campo == 2
            assert coord.hermeneutica == 7
            assert coord.tempo is None
            assert coord.paradigma is None

    def test_break_e_continue_fora_de_laco_emitem_flow_error(self):
        mod = compilar_codigo("funcao f() { quebra; } funcao g() { continua; }")
        ops_f = [i.opcode for i in mod.blocos[1].instrucoes]
        ops_g = [i.opcode for i in mod.blocos[2].instrucoes]
        assert "FLOW_ERROR" in ops_f
        assert "FLOW_ERROR" in ops_g


class TestConstrutosNaoSuportados:
    @pytest.mark.parametrize(
        "codigo, termo",
        [
            ("NOM classe Pessoa { String nome; }", "classe"),
            ("paralelo { Int x = 1; }", "paralelo"),
            ("em python { Int x = 1; }", "em"),
            (
                """
[bloco]
  ¡codigo!
    Int x = 1;
  !/codigo!
  [subescritas]
    ¿python?
    x = 2
    ?/python?
  [/subescritas]
[/bloco]
""",
                "subescrita",
            ),
            (
                """
[bloco]
  ¡codigo!
    Int x = 1;
  !/codigo!
  [compensacao]
    $$erro]
      Int y = 2;
    $$/erro$$
  [/compensacao]
[/bloco]
""",
                "compensação",
            ),
        ],
    )
    def test_recusa_com_nao_suportado_e_linha(self, codigo, termo):
        with pytest.raises(ErroCompilacao) as exc:
            compilar_codigo(codigo)
        msg = str(exc.value)
        assert "não suportado" in msg
        assert "linha " in msg
        assert termo in msg

    def test_recusa_importar_e_no_desconhecido_com_linha(self):
        ast_imp = Programa(elementos=[Importar(modulo="math", lineno=7)], lineno=1)
        with pytest.raises(ErroCompilacao, match=r"importar não suportado.*linha 7"):
            compilar_ast(ast_imp)

        ast_desc = Programa(elementos=[NoInventado(dado=1, lineno=19)], lineno=1)
        with pytest.raises(
            ErroCompilacao, match=r"NoInventado.*não suportado.*linha 19"
        ):
            compilar_ast(ast_desc)

    def test_erro_sintaxe_e_erro_gurumatrix_na_compilacao(self):
        with pytest.raises(ErroCompilacao):
            compilar_codigo("Int x = ;")

        with pytest.raises(ErroGuruMatrix, match=r"linha \d+"):
            compilar_codigo("""
[bloco]
  [sobrescrita]
    [nivel="invalido_xyz"]
  [/sobrescrita]
  ¡codigo!
    Int x = 1;
  !/codigo!
[/bloco]
""")


class TestFormatoGurub:
    def test_serializacao_secoes_autoria_e_sha256(self):
        mod = compilar_codigo("Int x = 42; escrever(x);", autoria="Equipe GuruDev")
        texto = serializar_gurub(mod)

        assert "[HEADER]\n" in texto
        assert "[CONTEXT]\n" in texto
        assert "[CONSTANTS]\n" in texto
        assert "[CODEBLOCKS]\n" in texto
        assert "[FOOTER]\n" in texto

        antes_footer, footer = texto.split("[FOOTER]\n", 1)
        digest_esperado = hashlib.sha256(antes_footer.encode("utf-8")).hexdigest()
        assert calcular_sha256_corpo(antes_footer) == digest_esperado
        assert f"Checksum: SHA256-{digest_esperado}" in footer
        assert "Authorship: Equipe GuruDev" in footer
        # Rodape NAO chama autoria de assinatura
        assert "Signature:" not in footer

    def test_compilar_arquivo_salva_gurub_ao_lado_do_fonte(self, tmp_path: Path):
        fonte = tmp_path / "programa.guru"
        fonte.write_text("Int a = 2 + 3; escrever(a);\n", encoding="utf-8")

        esperado = caminho_gurub_padrao(fonte)
        assert esperado == tmp_path / "programa.gurub"

        destino, mod = compilar_arquivo(fonte)
        assert destino == esperado
        assert destino.is_file()
        assert mod.checksum is not None
        conteudo = destino.read_text(encoding="utf-8")
        assert "Source: programa.guru" in conteudo
        assert f"Checksum: SHA256-{mod.checksum}" in conteudo
