"""Testes unitarios da Etapa A — GuruMatrix 5D."""

import json
import pytest

from gurudev.ast_nodes import Bloco, DeclaracaoVariavel, Literal, Programa, Sobrescrita
from gurudev.erros import GuruDevError
from gurudev.gurumatrix import (
    COORDENADA_VAZIA,
    EIXO_CAMPO,
    EIXO_HERMENEUTICA,
    EIXO_ONTOLOGIA,
    EIXO_TEMPO,
    NIVEIS_ESTENDIDOS,
    Coordenada5D,
    ErroGuruMatrix,
    GuruMatrix,
    extrair_coordenada_bloco,
    extrair_matriz,
    indice_para_rotulo,
    normalizar_rotulo,
    rotulo_para_indice,
    validar_campo,
    validar_hermeneutica,
    validar_ontologia,
    validar_paradigma,
    validar_tempo,
)
from gurudev.parser import parse


class TestEixosEValidacao:
    def test_tamanhos_dos_eixos_e_contagem_base_1(self):
        assert len(EIXO_ONTOLOGIA) == 10
        assert len(EIXO_CAMPO) == 10
        assert len(EIXO_HERMENEUTICA) == 7
        assert len(NIVEIS_ESTENDIDOS) == 6
        assert len(EIXO_TEMPO) == 5

        assert [i for i, _, _ in EIXO_ONTOLOGIA] == list(range(1, 11))
        assert [i for i, _, _ in EIXO_CAMPO] == list(range(1, 11))
        assert [i for i, _, _ in EIXO_HERMENEUTICA] == list(range(1, 8))
        assert [i for i, _, _ in NIVEIS_ESTENDIDOS] == list(range(8, 14))
        assert [i for i, _, _ in EIXO_TEMPO] == list(range(1, 6))

    @pytest.mark.parametrize(
        "eixo, rotulo, esperado",
        [
            ("ontologia", "Substância", 1),
            ("ontologia", "SUBSTANCIA", 1),
            ("ontologia", "Relação", 4),
            ("ontologia", "Condição", 8),
            ("ontologia", "Ação", 9),
            ("ontologia", "PAIXÃO", 10),
            ("campo", "Arte", 1),
            ("campo", "Ciência", 2),
            ("campo", "Filosofia", 3),
            ("campo", "Tradição Espiritual", 4),
            ("campo", "espiritual", 4),
            ("campo", "ESPIRITUAL", 4),
            ("campo", "Equivalência", 7),
            ("campo", "Compensação", 10),
            ("campo", "geral", None),
            ("campo", "GERAL", None),
            ("hermeneutica", "Literal", 1),
            ("hermeneutica", "Alegórico", 2),
            ("hermeneutica", "Místico", 4),
            ("hermeneutica", "Estético", 6),
            ("hermeneutica", "Ontológico", 7),
            ("hermeneutica", "Holístico", None),
            ("hermeneutica", "Linguístico", None),
            ("tempo", "Compilação", 1),
            ("tempo", "Interpretação", 2),
            ("tempo", "Execução Linear", 3),
            ("tempo", "execucao_linear", 3),
            ("tempo", "Execução Paralela", 4),
            ("tempo", "Visualização", 5),
            ("tempo", "Visualização/Educação", 5),
        ],
    )
    def test_rotulo_para_indice_com_acentos_e_maiusculas(self, eixo, rotulo, esperado):
        assert rotulo_para_indice(eixo, rotulo) == esperado

    def test_indice_para_rotulo_ida_e_volta(self):
        for idx, canon, exib in EIXO_ONTOLOGIA:
            assert indice_para_rotulo("ontologia", idx) == exib
            assert indice_para_rotulo("ontologia", idx, canonico=True) == canon
            assert validar_ontologia(idx) == idx
        for idx, canon, exib in EIXO_CAMPO:
            assert indice_para_rotulo("campo", idx) == exib
            assert indice_para_rotulo("campo", idx, canonico=True) == canon
            assert validar_campo(idx) == idx
        for idx, canon, exib in EIXO_HERMENEUTICA:
            assert indice_para_rotulo("hermeneutica", idx) == exib
            assert indice_para_rotulo("hermeneutica", idx, canonico=True) == canon
            assert validar_hermeneutica(idx) == (idx, None)
        for idx, canon, exib in EIXO_TEMPO:
            assert indice_para_rotulo("tempo", idx) == exib
            assert indice_para_rotulo("tempo", idx, canonico=True) == canon
            assert validar_tempo(idx) == idx

    def test_niveis_8_a_13_aceitos_fora_da_matriz(self):
        for idx, canon, exib in NIVEIS_ESTENDIDOS:
            assert validar_hermeneutica(exib) == (None, canon)
            assert validar_hermeneutica(canon.upper()) == (None, canon)
            assert validar_hermeneutica(idx) == (None, canon)

    def test_paradigma_aberto_e_normalizado(self):
        assert validar_paradigma(None) is None
        assert validar_paradigma("Orientado a Objetos") == "orientado_a_objetos"
        assert validar_paradigma("Quântico") == "quantico"
        assert validar_paradigma("Python") == "python"
        assert normalizar_rotulo("  Ação-Simbólica ") == "acao_simbolica"

    @pytest.mark.parametrize(
        "fn, invalido",
        [
            (validar_ontologia, 0),
            (validar_ontologia, 11),
            (validar_ontologia, -1),
            (validar_ontologia, True),
            (validar_ontologia, "inexistente"),
            (validar_campo, 0),
            (validar_campo, 11),
            (validar_campo, False),
            (validar_campo, "desconhecido"),
            (validar_hermeneutica, 0),
            (validar_hermeneutica, 14),
            (validar_hermeneutica, True),
            (validar_hermeneutica, "basico"),
            (validar_tempo, 0),
            (validar_tempo, 6),
            (validar_tempo, True),
            (validar_tempo, "execucao"),
            (validar_paradigma, ""),
            (validar_paradigma, "   "),
            (validar_paradigma, 123),
        ],
    )
    def test_valores_fora_dos_eixos_geram_erro_com_linha(self, fn, invalido):
        with pytest.raises(ErroGuruMatrix, match=r"linha 42"):
            fn(invalido, lineno=42)
        assert issubclass(ErroGuruMatrix, GuruDevError)

    def test_indice_para_rotulo_erros(self):
        with pytest.raises(ErroGuruMatrix):
            indice_para_rotulo("ontologia", 0)
        with pytest.raises(ErroGuruMatrix):
            indice_para_rotulo("campo", 11)
        with pytest.raises(ErroGuruMatrix):
            indice_para_rotulo("hermeneutica", 8)
        with pytest.raises(ErroGuruMatrix):
            indice_para_rotulo("tempo", True)
        with pytest.raises(ErroGuruMatrix):
            indice_para_rotulo("desconhecido", 1)
        with pytest.raises(ErroGuruMatrix):
            rotulo_para_indice("paradigma", "imperativo")


class TestCoordenadaEMatrizEsparsa:
    def test_coordenada_ausente_permanece_ausente(self):
        c = Coordenada5D.criar()
        assert c == COORDENADA_VAZIA
        assert c.vazia()
        assert c.chave() == (None, None, None, None, None)

    def test_coordenada_serializacao_dict(self):
        c = Coordenada5D.criar(
            ontologia="Ação",
            campo="espiritual",
            hermeneutica="Holístico",
            tempo="visualizacao",
            paradigma="Funcional",
            padroes_parser=("tempo",),
        )
        assert c.ontologia == 9
        assert c.campo == 4
        assert c.hermeneutica is None
        assert c.nivel_estendido == "holistico"
        assert c.tempo == 5
        assert c.paradigma == "funcional"

        d = c.para_dict()
        assert d["rotulos"]["campo"] == "Tradição Espiritual"
        assert d["rotulos"]["nivel_estendido"] == "Holístico"
        reconstruida = Coordenada5D.de_dict(d)
        assert reconstruida == c

    def test_coordenada_de_dict_invalida(self):
        with pytest.raises(ErroGuruMatrix, match="campos desconhecidos"):
            Coordenada5D.de_dict({"extra": 1}, lineno=5)
        with pytest.raises(ErroGuruMatrix, match="esperado objeto"):
            Coordenada5D.de_dict("nao_dict", lineno=5)  # type: ignore[arg-type]
        with pytest.raises(ErroGuruMatrix, match="simultaneamente"):
            Coordenada5D.criar(hermeneutica="literal", nivel_estendido="holistico")
        with pytest.raises(ErroGuruMatrix, match="pertence a matriz"):
            Coordenada5D.criar(nivel_estendido="literal")

    def test_matriz_esparsa_consulta_celula_e_plano(self):
        m = GuruMatrix()
        c1 = Coordenada5D.criar(
            ontologia="substancia",
            campo="ciencia",
            hermeneutica="literal",
            tempo="compilacao",
            paradigma="imperativo",
        )
        c2 = Coordenada5D.criar(
            ontologia="acao",
            campo="ciencia",
            hermeneutica="ontologico",
            tempo="execucao_linear",
            paradigma="funcional",
        )
        c3 = Coordenada5D.criar(
            ontologia="acao",
            campo="geral",
            hermeneutica="holistico",
            paradigma="funcional",
        )

        m.inserir(c1, linha=10, tipo_no="Bloco")
        m.inserir(c2, linha=20, tipo_no="DefinicaoFuncao", nome="calcular")
        m.inserir(c3, linha=30, tipo_no="DeclaracaoVariavel", nome="x")

        assert m.celulas_ocupadas == 3
        assert len(m.registros) == 3
        assert m.indice_paradigma("imperativo") == 1
        assert m.indice_paradigma("Funcional") == 2

        exata = m.consultar_celula(
            ontologia="Substância",
            campo="Ciência",
            hermeneutica="Literal",
            tempo="Compilação",
            paradigma="Imperativo",
        )
        assert len(exata) == 1
        assert exata[0].linha == 10

        vazia = m.consultar_celula(ontologia="paixao")
        assert vazia == []

        por_campo = m.consultar_plano(campo="ciencia")
        assert [r.linha for r in por_campo] == [10, 20]

        por_ont_e_par = m.consultar_plano(ontologia="acao", paradigma="funcional")
        assert [r.linha for r in por_ont_e_par] == [20, 30]

        sem_campo = m.consultar_plano(campo=None)
        assert [r.linha for r in sem_campo] == [30]

        por_estendido = m.consultar_plano(hermeneutica="holistico")
        assert [r.linha for r in por_estendido] == [30]

        por_estendido2 = m.consultar_plano(nivel_estendido="holistico")
        assert [r.linha for r in por_estendido2] == [30]

    def test_saida_tabela_e_json(self):
        m = GuruMatrix()
        c = Coordenada5D.criar(
            ontologia="relacao",
            campo="espiritual",
            hermeneutica="ontologico",
            paradigma="quantico",
        )
        m.inserir(c, linha=7, tipo_no="DefinicaoFuncao", nome="medir")

        tabela = m.formatar_tabela()
        assert "4:Relação" in tabela
        assert "4:Tradição Espiritual" in tabela
        assert "7:Ontológico" in tabela
        assert "quantico" in tabela
        assert "medir" in tabela

        dados = json.loads(m.formatar_json())
        assert dados["versao"] == "GuruMatrix[5D]"
        assert dados["total_registros"] == 1
        assert dados["celulas_ocupadas"] == 1
        assert dados["paradigmas_observados"] == {"quantico": 1}
        assert dados["registros"][0]["coordenada"]["ontologia"] == 4
        assert dados["registros"][0]["coordenada"]["campo"] == 4


class TestExtracaoDeAstEDefaultsDoParser:
    def test_distingue_paradigma_declarado_de_padrao_do_parser(self):
        src_sem = """
[bloco]
  [sobrescrita]
    [nivel="literal"]
    [clave="ciencia"]
    [ont="acao"]
  [/sobrescrita]
  ¡codigo!
    Int x = 1;
  !/codigo!
[/bloco]
"""
        ast_sem = parse(src_sem, debug=False)
        assert ast_sem is not None
        bloco_sem = ast_sem.elementos[0]
        # O parser preencheu defaults em gm_tempo e gm_paradigma
        assert bloco_sem.gm_tempo == "compilacao"
        assert bloco_sem.gm_paradigma == "imperativo"

        coord_sem = extrair_coordenada_bloco(bloco_sem)
        # Coordenadas ausentes ficam ausentes; defaults sao registrados
        assert coord_sem.tempo is None
        assert coord_sem.paradigma is None
        assert coord_sem.padroes_parser == ("paradigma", "tempo")
        assert coord_sem.ontologia == 9
        assert coord_sem.campo == 2
        assert coord_sem.hermeneutica == 1

        src_com = """
$$bloco$$
  $$sobrescrita$$
    $$nivel="ontologico"$$
    $$clave="geral"$$
    $$paradigma="imperativo"$$
  $$/sobrescrita$$
  ¡codigo!
    Int y = 2;
  !/codigo!
$$/bloco$$
"""
        ast_com = parse(src_com, debug=False)
        assert ast_com is not None
        coord_com = extrair_coordenada_bloco(ast_com.elementos[0])
        assert coord_com.paradigma == "imperativo"
        assert coord_com.campo is None  # "geral" => sem campo
        assert coord_com.hermeneutica == 7
        assert coord_com.tempo is None
        assert coord_com.padroes_parser == ("tempo",)

    def test_top_level_sem_bloco_tem_coordenada_vazia(self):
        ast = parse("Int a = 10; escrever(a);", debug=False)
        assert ast is not None
        m = extrair_matriz(ast)
        assert len(m.registros) == 2
        for reg in m.registros:
            assert reg.coordenada.vazia()

    def test_bloco_com_valor_fora_dos_eixos_falha_com_linha(self):
        src = """
$$bloco$$
  $$sobrescrita$$
    $$nivel="basico"$$
    $$clave="ciencia"$$
  $$/sobrescrita$$
  ¡codigo!
    Int x = 1;
  !/codigo!
$$/bloco$$
"""
        ast = parse(src, debug=False)
        assert ast is not None
        with pytest.raises(ErroGuruMatrix, match=r"linha \d+"):
            extrair_matriz(ast)

    def test_no_programatico_com_tempo_declarado_e_futuro_sobrescrita_tempo(self):
        sob = Sobrescrita(lineno=12, ontologia="qualidade", clave="arte")
        setattr(sob, "tempo", "visualizacao")
        bloco = Bloco(
            lineno=11,
            sobrescrita=sob,
            codigo=[
                DeclaracaoVariavel(
                    lineno=15,
                    tipo="Int",
                    nome="z",
                    valor=Literal(valor=1, tipo="int", lineno=15),
                )
            ],
            gm_ontologia="qualidade",
            gm_campo="arte",
            gm_tempo="compilacao",
            gm_paradigma="imperativo",
        )
        m = extrair_matriz(Programa(elementos=[bloco], lineno=1))
        assert len(m.registros) == 2
        assert m.registros[0].coordenada.tempo == 5
        assert m.registros[1].coordenada.tempo == 5
        assert m.registros[0].coordenada.padroes_parser == ("paradigma",)

    def test_ast_nula_falha_com_linha(self):
        with pytest.raises(ErroGuruMatrix, match="linha 0"):
            extrair_matriz(None)  # type: ignore[arg-type]
