"""Modulo gurudev.gurumatrix: eixos, validacao, indices, matriz e comando."""

import json
import os
import subprocess
import sys

import pytest

from gurudev import GuruDevError, interpretar, parse
from gurudev import gurumatrix as gm

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PROGRAMA = """Int fora = 1;
[bloco]
  [sobrescrita]
    "Contexto: energia"
    [nivel="ontologico"]
    [clave="ciência"]
    [ont="relacao"]
    [raiz="FIS"]
    [paradigma="funcional"]
    [tempo="execucao linear"]
  [/sobrescrita]
  ¡codigo!
    funcao energia(Float m) -> Float { retorna m * 9.0; }
    Float e = energia(2.0);
    classe Corpo { Float massa = 0.0; }
    escrever(e);
  !/codigo!
[/bloco]
[bloco]
  [sobrescrita]
    [nivel="holistico"]
    [clave="geral"]
    [ont="fazer"]
    [paradigma="qiskit"]
  [/sobrescrita]
  ¡codigo!
    escrever("ok");
  !/codigo!
[/bloco]
[bloco]
  ¡codigo!
    Int sem = 2;
  !/codigo!
[/bloco]
"""


def _cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", *args],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
    )


def _bloco(atributos, codigo="Int x = 1;"):
    return (
        f"[bloco]\n[sobrescrita]\n{atributos}\n[/sobrescrita]\n"
        f"¡codigo!\n{codigo}\n!/codigo!\n[/bloco]\n"
    )


# ---------------------------------------------------------------- eixos


def test_tamanho_dos_eixos():
    assert [gm.tamanho_do_eixo(e) for e in "ijkt"] == [10, 10, 7, 5]
    assert gm.tamanho_do_eixo("l") is None  # lista aberta
    assert gm.tamanho_do_eixo("l", gm.Paradigmas()) == 6
    assert len(gm.NIVEIS_ANOTACAO) == 6
    assert gm.RELACOES_SEMANTICAS == (
        "similitude",
        "homologia",
        "equivalencia",
        "simetria",
        "equilibrio",
        "compensacao",
    )


@pytest.mark.parametrize(
    "eixo, rotulo, indice",
    [
        ("i", "substancia", 1),
        ("i", "Substância", 1),
        ("i", "paixao", 10),
        ("i", "ter", 8),
        ("i", "fazer", 9),
        ("i", "sofrer", 10),
        ("j", "arte", 1),
        ("j", "tradicao espiritual", 4),
        ("j", "Tradição Espiritual", 4),
        ("j", "espiritual", 4),
        ("j", "compensacao", 10),
        ("k", "literal", 1),
        ("k", "ONTOLOGICO", 7),
        ("t", "compilacao", 1),
        ("t", "Execução Paralela", 4),
        ("t", "Visualização/Educação", 5),
        ("l", "Orientado a Objetos", 1),
        ("l", "javascript", 6),
    ],
)
def test_rotulo_para_indice_a_partir_de_1(eixo, rotulo, indice):
    assert gm.indice_de(eixo, rotulo) == indice
    assert gm.indice_de(eixo, gm.rotulo_de(eixo, indice)) == indice


def test_ida_e_volta_em_todos_os_eixos_fechados():
    for eixo, rotulos in (("i", gm.EIXO_I), ("j", gm.EIXO_J), ("k", gm.EIXO_K)):
        for n, rotulo in enumerate(rotulos, start=1):
            assert gm.indice_de(eixo, rotulo) == n
            assert gm.rotulo_de(eixo, n) == rotulo


def test_ausente_fica_ausente():
    assert gm.indice_de("i", None) is None
    assert gm.indice_de("j", "geral") is None  # sem campo definido
    assert gm.canonico("j", "Geral") is None
    assert gm.coordenada().vazia()
    assert gm.coordenada().indices() == (None,) * 5
    assert gm.coordenada().texto() == "GuruMatrix[-][-][-][-][-]"


def test_niveis_8_a_13_sao_anotacao_fora_da_matriz():
    for nivel in gm.NIVEIS_ANOTACAO:
        assert gm.indice_de("k", nivel) is None
        assert gm.anotacao_de_nivel(nivel) == nivel
        coord = gm.coordenada(k=nivel)
        assert coord.k is None and coord.anotacoes == (("nivel", nivel),)
    assert gm.anotacao_de_nivel("literal") is None
    assert gm.anotacao_de_nivel(None) is None


@pytest.mark.parametrize(
    "eixo, valor, trecho",
    [
        ("j", "banana", 'clave="banana" esta fora do eixo j'),
        ("i", "banana", 'ont="banana" esta fora do eixo i'),
        ("k", "basico", 'nivel="basico" esta fora do eixo k'),
        ("t", "presente", 'tempo="presente" esta fora do eixo t'),
        ("t", "execution", "fora do eixo t"),
        ("i", "posicao", "fora do eixo i"),
        ("k", "8", "fora do eixo k"),
        ("l", "  ", "valor vazio no eixo l"),
    ],
)
def test_valor_fora_do_eixo_e_erro_com_a_linha(eixo, valor, trecho):
    with pytest.raises(gm.ErroDeEixo, match=trecho) as erro:
        gm.canonico(eixo, valor, linha=7)
    assert erro.value.linha == 7
    assert "(linha 7)" in str(erro.value)
    assert isinstance(erro.value, GuruDevError)


@pytest.mark.parametrize(
    "chamada",
    [
        lambda: gm.rotulo_de("i", 0),
        lambda: gm.rotulo_de("i", 11),
        lambda: gm.rotulo_de("k", 8),
        lambda: gm.rotulo_de("t", "1"),
        lambda: gm.rotulo_de("j", True),
        lambda: gm.rotulo_de("l", 7),
        lambda: gm.rotulo_de("x", 1),
        lambda: gm.indice_de("z", "arte"),
        lambda: gm.normalizar(5),
        lambda: gm.tamanho_do_eixo("w"),
    ],
)
def test_indice_ou_eixo_invalido(chamada):
    with pytest.raises(gm.ErroDeEixo):
        chamada()


def test_eixo_l_e_lista_aberta():
    paradigmas = gm.Paradigmas()
    assert paradigmas.indice("funcional") == 2
    assert paradigmas.indice("qiskit") == 7  # novo: entra no fim
    assert paradigmas.indice("Rust") == 8
    assert paradigmas.indice("qiskit") == 7
    assert paradigmas.rotulo(8) == "rust"
    assert paradigmas.indice("cobol", registrar=False) is None
    assert len(paradigmas) == 8
    assert len(gm.Paradigmas()) == 6  # cada lista e independente


# ---------------------------------------------------------------- matriz


def _matriz():
    matriz, problemas = gm.classificar(parse(PROGRAMA), "prog.guru")
    assert problemas == []
    return matriz


def test_classifica_blocos_e_declaracoes():
    matriz = _matriz()
    assert matriz.chaves() == [(4, 2, 7, 3, 2), (9, None, None, None, 7)]
    primeira = matriz.celulas[(4, 2, 7, 3, 2)]
    assert [(e.tipo, e.nome, e.linha) for e in primeira] == [
        ("bloco", "FIS", 2),
        ("funcao", "energia", 13),
        ("variavel", "e", 14),
        ("classe", "Corpo", 15),
    ]
    assert (
        primeira[0].coordenada.texto(matriz.paradigmas) == "GuruMatrix[4][2][7][3][2]"
    )
    segunda = matriz.celulas[(9, None, None, None, 7)][0]
    assert dict(segunda.coordenada.anotacoes) == {
        "nivel": "holistico",
        "clave": "geral",
    }
    assert [(e.tipo, e.nome) for e in matriz.sem_coordenadas] == [
        ("variavel", "fora"),
        ("bloco", None),
        ("variavel", "sem"),
    ]
    assert all(e.arquivo == "prog.guru" for e in matriz.entradas())


def test_consulta_por_celula():
    matriz = _matriz()
    assert len(matriz.celula(4, 2, 7, 3, 2)) == 4
    assert (
        len(
            matriz.celula(
                "relacao", "ciencia", "ontologico", "execucao_linear", "funcional"
            )
        )
        == 4
    )
    assert len(matriz.celula(i="acao", l="qiskit")) == 1
    assert matriz.celula(i="acao") == []  # l ausente nao e a mesma celula
    assert matriz.celula(1, 1, 1, 1, 1) == []
    assert matriz.celula(i="acao", l="cobol") == []
    with pytest.raises(gm.ErroDeEixo):
        matriz.celula(i=11)
    with pytest.raises(gm.ErroDeEixo):
        matriz.celula(j="banana")


def test_consulta_por_plano():
    matriz = _matriz()
    assert len(matriz.plano(i="relacao")) == 4
    assert len(matriz.plano(i=9)) == 1
    assert len(matriz.plano(j=None)) == 1  # j ausente
    assert len(matriz.plano(i="relacao", j="ciencia", k=7)) == 4
    assert matriz.plano(k="literal") == []
    assert matriz.contagem("i", "j") == {(4, 2): 4, (9, None): 1}
    assert matriz.contagem("k", "l") == {(7, 2): 4, (None, 7): 1}
    with pytest.raises(gm.ErroDeEixo, match="ao menos um eixo"):
        matriz.plano()
    with pytest.raises(gm.ErroDeEixo, match="eixo desconhecido"):
        matriz.plano(x=1)
    with pytest.raises(gm.ErroDeEixo):
        matriz.contagem("i", "q")


def test_matriz_e_esparsa():
    matriz = _matriz()
    assert len(matriz.celulas) == 2  # de 10*10*7*5*l celulas possiveis
    vazia = gm.GuruMatrix()
    assert vazia.chaves() == [] and vazia.entradas() == []
    assert vazia.adicionar(gm.Entrada(gm.Coordenada(), "variavel", "x")) is None
    assert vazia.adicionar(gm.Entrada(gm.coordenada(i="acao"), "funcao", "f")) == (
        9,
        None,
        None,
        None,
        None,
    )


def test_valores_fora_dos_eixos_viram_problemas_com_arquivo_e_linha():
    codigo = _bloco('[nivel="basico"]\n[clave="banana"]\n[ont="acao"]\n[tempo="ontem"]')
    matriz, problemas = gm.classificar(parse(codigo), "p.guru")
    assert [(p.eixo, p.valor, p.linha, p.arquivo) for p in problemas] == [
        ("j", "banana", 4, "p.guru"),
        ("k", "basico", 3, "p.guru"),
        ("t", "ontem", 6, "p.guru"),
    ]
    assert matriz.chaves() == [(9, None, None, None, None)]  # o invalido fica ausente
    assert len(gm.validar(parse(codigo))) == 3
    with pytest.raises(gm.ErroDeEixo, match='clave="banana"'):
        gm.coordenada_da_sobrescrita(parse(codigo).elementos[0].sobrescrita)
    assert gm.coordenada_da_sobrescrita(None).vazia()


def test_padroes_antigos_da_ast_nao_entram_na_matriz():
    bloco = parse(_bloco('"so contexto"')).elementos[0]
    assert (bloco.gm_tempo, bloco.gm_paradigma) == ("compilacao", "imperativo")
    assert gm.coordenada_da_sobrescrita(bloco.sobrescrita).vazia()


def test_sobrescrita_com_colchetes_e_com_cifroes_da_no_mesmo():
    colchetes = parse(_bloco('[paradigma="funcional"]\n[tempo="compilacao"]'))
    cifroes = parse(_bloco('$$paradigma="funcional"$$\n$$tempo="compilacao"$$'))
    for ast in (colchetes, cifroes):
        coord = gm.coordenada_da_sobrescrita(ast.elementos[0].sobrescrita)
        assert (coord.t, coord.l) == ("compilacao", "funcional")
        assert ast.elementos[0].gm_tempo == "compilacao"
        assert ast.elementos[0].sobrescrita.contextos == []


# ------------------------------------------------- nunca muda o resultado


def test_coordenadas_nao_mudam_o_resultado_do_programa(capsys):
    codigo = "Int x = 6 * 7;\nescrever(x);\n"
    interpretar(codigo)
    sem_bloco = capsys.readouterr().out
    for atributos in (
        '[nivel="literal"]\n[clave="arte"]\n[ont="acao"]',
        '[nivel="mistico"]\n[clave="filosofia"]\n[tempo="interpretacao"]',
        '[nivel="historico"]\n[clave="geral"]\n[paradigma="lua"]',
        '[nivel="basico"]\n[clave="banana"]',  # fora dos eixos: so o check acusa
    ):
        interpretar(_bloco(atributos, codigo))
        assert capsys.readouterr().out == sem_bloco


# ---------------------------------------------------------------- comando


def test_comando_matriz_em_tabela(tmp_path):
    arquivo = tmp_path / "prog.guru"
    arquivo.write_text(PROGRAMA, encoding="utf-8")
    r = _cli("matriz", str(arquivo))
    assert r.returncode == 0, r.stdout
    linhas = r.stdout.splitlines()
    assert linhas[0] == f"GuruMatrix[i][j][k][t][l] — {arquivo}"
    assert linhas[2].split() == "linha tipo nome i j k t l anotacoes".split()
    assert (
        linhas[4].split()
        == (
            "2 bloco FIS 4 relacao 2 ciencia 7 ontologico "
            "3 execucao_linear 2 funcional -"
        ).split()
    )
    assert "9 acao" in linhas[8] and "7 qiskit" in linhas[8]
    assert "clave=geral, nivel=holistico" in linhas[8]
    assert "Entradas: 5 | celulas ocupadas: 2 | sem coordenadas" in r.stdout
    assert "ok" not in r.stdout.split()  # o programa nao foi executado


def test_comando_matriz_em_json(tmp_path):
    arquivo = tmp_path / "prog.guru"
    arquivo.write_text(PROGRAMA, encoding="utf-8")
    r = _cli("matriz", "--json", str(arquivo))
    assert r.returncode == 0, r.stdout
    dados = json.loads(r.stdout)
    assert dados["indices_a_partir_de"] == 1
    assert dados["arquivo"] == str(arquivo)
    assert [c["coordenada"] for c in dados["celulas_ocupadas"]] == [
        [4, 2, 7, 3, 2],
        [9, None, None, None, 7],
    ]
    funcao = dados["entradas"][1]
    assert (funcao["tipo"], funcao["nome"], funcao["linha"]) == (
        "funcao",
        "energia",
        13,
    )
    assert funcao["coordenada"]["i"] == {"indice": 4, "rotulo": "relacao"}
    assert funcao["coordenada"]["t"] == {"indice": 3, "rotulo": "execucao_linear"}
    ultimo = dados["entradas"][-1]
    assert ultimo["coordenada"]["j"] is None and ultimo["coordenada"]["k"] is None
    assert ultimo["anotacoes"] == {"nivel": "holistico", "clave": "geral"}
    assert len(dados["sem_coordenadas"]) == 3
    assert dados["eixos"]["l"]["rotulos"][-1] == "qiskit"
    assert dados["eixos"]["l"]["lista_aberta"] is True


def test_comando_matriz_consultas(tmp_path):
    arquivo = tmp_path / "prog.guru"
    arquivo.write_text(PROGRAMA, encoding="utf-8")
    r = _cli("matriz", "--celula=4,2,7,3,2", "--json", str(arquivo))
    assert [e["nome"] for e in json.loads(r.stdout)["entradas"]] == [
        "FIS",
        "energia",
        "e",
        "Corpo",
    ]
    r = _cli("matriz", "--celula", "acao,-,-,-,qiskit", str(arquivo))
    assert "Entradas: 1 |" in r.stdout and "Consulta: celula" in r.stdout
    r = _cli("matriz", "--plano=i=relacao,k=7", "--json", str(arquivo))
    dados = json.loads(r.stdout)
    assert len(dados["entradas"]) == 4
    assert dados["consulta"] == {"tipo": "plano", "valor": "i=relacao,k=7"}
    r = _cli("matriz", "--plano=k=literal", str(arquivo))
    assert r.returncode == 0 and "(nenhuma entrada)" in r.stdout

    for args, trecho in [
        (["--celula=1,2,3"], "cinco valores"),
        (["--celula=11,1,1,1,1"], "fora do eixo i"),
        (["--plano=x=1"], "eixo desconhecido"),
        (["--plano=acao"], "pares eixo=valor"),
        (["--plano=j=banana"], "fora do eixo j"),
        (["--plano=i=1", "--celula=1,1,1,1,1"], "nao os dois"),
        (["--nao-existe"], "opcao desconhecida"),
    ]:
        r = _cli("matriz", *args, str(arquivo))
        assert r.returncode == 1, args
        assert trecho in r.stdout, args
    # depois do arquivo nada e opcao do gurudev: sobra e recusada
    for sobra in ("sobra", "--json"):
        r = _cli("matriz", str(arquivo), sobra)
        assert r.returncode == 1 and "argumento inesperado" in r.stdout, sobra


def test_comando_matriz_recusa_valor_fora_dos_eixos(tmp_path):
    arquivo = tmp_path / "ruim.guru"
    arquivo.write_text(_bloco('[clave="banana"]\n[ont="acao"]'), encoding="utf-8")
    for comando in ("matriz", "check"):
        r = _cli(comando, str(arquivo))
        assert r.returncode == 1
        assert f'{arquivo}:3: erro: clave="banana" esta fora do eixo j' in r.stdout
        assert "(linha 3)" in r.stdout
    r = _cli("matriz")
    assert r.returncode == 1 and "especifique um arquivo" in r.stdout


def test_run_avisa_e_o_modo_estrito_recusa(tmp_path):
    arquivo = tmp_path / "ruim.guru"
    arquivo.write_text(
        _bloco('[clave="banana"]', 'escrever("rodou");'), encoding="utf-8"
    )
    r = _cli("run", str(arquivo))
    assert (r.returncode, r.stdout) == (0, "rodou\n")  # o resultado nao muda
    assert "aviso: " in r.stderr and 'clave="banana"' in r.stderr
    assert "(linha 3)" in r.stderr

    r = _cli("run", "--matriz-estrita", str(arquivo))
    assert r.returncode == 1
    assert "rodou" not in r.stdout
    assert "nada foi executado" in r.stdout and "erro: " in r.stderr

    bom = tmp_path / "bom.guru"
    bom.write_text(_bloco('[clave="arte"]', 'escrever("rodou");'), encoding="utf-8")
    r = _cli("run", "--matriz-estrita", str(bom))
    assert (r.returncode, r.stdout, r.stderr) == (0, "rodou\n", "")


def test_matriz_inclui_os_modulos_importados(tmp_path):
    (tmp_path / "lib.guru").write_text(
        _bloco('[ont="quantidade"]', "funcao dois() -> Int { retorna 2; }"),
        encoding="utf-8",
    )
    principal = tmp_path / "p.guru"
    principal.write_text(
        'importar "lib.guru" como lib;\n' + _bloco('[ont="acao"]'), encoding="utf-8"
    )
    r = _cli("matriz", "--json", str(principal))
    dados = json.loads(r.stdout)
    assert [c["coordenada"][0] for c in dados["celulas_ocupadas"]] == [2, 9]
    arquivos = {os.path.basename(e["arquivo"]) for e in dados["entradas"]}
    assert arquivos == {"p.guru", "lib.guru"}
