"""Indices, objeto literal e constantes nativas (PAR-02)."""

import pytest

from gurudev import nativas
from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.parser import parse


def _saida(codigo, capsys):
    ast = parse(codigo)
    assert ast is not None, codigo
    Interpreter().interpretar(ast)
    return capsys.readouterr().out.strip().split("\n")


CASOS_VALIDOS = {
    "le_lista": ("Array a = [10, 20]; escrever(a[0], a[1]);", ["10 20"]),
    "altera_lista": ("Array a = [1, 2]; a[1] = 99; escrever(a[1]);", ["99"]),
    "indice_calculado": (
        "Array a = [1, 2, 3]; Int i = 1; escrever(a[i + 1], a[tamanho(a) - 1]);",
        ["3 3"],
    ),
    "lista_de_listas": (
        "Array m = [[1, 2], [3, 4]]; m[1][0] = 7; escrever(m[1][0], m[0][1]);",
        ["7 2"],
    ),
    "precedencia": (
        "Array a = [2, 5]; escrever(-a[0], a[0] + a[1] * 2, !(a[0] == 2));",
        ["-2 12 falso"],
    ),
    "le_texto": ('String t = "ação"; escrever(t[1], "abc"[2]);', ["ç c"]),
    "literal_e_chamada": (
        "funcao f() { return [4, 5]; } escrever(f()[1], [6, 7][0]);",
        ["5 6"],
    ),
    "objeto_vazio": ("Object o = {}; escrever(tamanho(o), tipo_de(o));", ["0 Object"]),
    "objeto_le_altera_cria": (
        'Object o = {"n": 1}; o["n"] = o["n"] + 1; o["x"] = 5;'
        ' escrever(o["n"], o.n, o["x"], tamanho(o));',
        ["2 2 5 2"],
    ),
    "objeto_aninhado_em_linhas": (
        'Object o = {\n  "lista": [1, {"z": verdadeiro}],\n  "vazio": {}\n};\n'
        'escrever(o["lista"][1]["z"]); o["lista"][0] = 8; escrever(o["lista"][0]);',
        ["verdadeiro", "8"],
    ),
    "chave_em_variavel": (
        'String k = "a"; Object o = {k: 1, k + "b": 2}; escrever(o["a"], o["ab"]);',
        ["1 2"],
    ),
    "atributo_de_classe": (
        "classe C { Array v; funcao iniciar() { this.v = [1, 2]; }"
        " funcao troca() { this.v[0] = 9; return this.v[0]; } }"
        " C c = C(); escrever(c.troca()); c.v[1] = 3; escrever(c.v[1]);",
        ["9", "3"],
    ),
    "json": (
        'Object o = de_json("{\\"a\\": [1, 2]}"); escrever(o["a"][1]);',
        ["2"],
    ),
    "igualdade": (
        'escrever({"a": 1} == {"a": 1}, {"a": 1} == {"a": verdadeiro});',
        ["verdadeiro falso"],
    ),
    "variavel_com_nome_de_marca": (
        "Int bloco = 1; Array a = [4, 5]; escrever(a[bloco]);",
        ["5"],
    ),
    "tipo_lista_de_classe": (
        "classe P { } P p = P(); P[] ps = [p]; P[][] m = [[p]]; escrever(tamanho(m));",
        ["1"],
    ),
    "constantes": ("escrever(arredondar(pi, 2), arredondar(euler, 2));", ["3.14 2.72"]),
    "constante_dentro_de_funcao_ins": (
        "funcao f() { return pi > 3; } escrever(INS.f());",
        ["verdadeiro"],
    ),
    "variavel_do_programa_prevalece": (
        "Int pi = 3; escrever(pi); pi = 4; escrever(pi);",
        ["3", "4"],
    ),
    "converter_string": (
        "escrever(converter_string(verdadeiro), converter_string(nulo),"
        " converter_string(2.0));",
        ["verdadeiro nulo 2.0"],
    ),
}


@pytest.mark.parametrize("codigo, esperado", CASOS_VALIDOS.values(), ids=CASOS_VALIDOS)
def test_uso_correto(codigo, esperado, capsys):
    assert _saida(codigo, capsys) == esperado


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("Array a = [1];\nescrever(a[1]);", r"fora dos limites.*tamanho 1 \(linha 2\)"),
        ("Array a = [1]; escrever(a[-1]);", "indice -1 fora dos limites"),
        ("Array a = [1]; a[1] = 2;", "fora dos limites"),
        ("Array a = []; a[0] = 2;", "fora dos limites"),
        ('Array a = [1]; escrever(a["0"]);', "indice de Array deve ser Int"),
        ("Array a = [1]; escrever(a[verdadeiro]);", "recebeu Bool"),
        ("Array a = [1]; escrever(a[0.0]);", "recebeu Float"),
        ('String t = "ab"; escrever(t[2]);', "String de tamanho 2"),
        ('String t = "ab"; t[0] = "c";', "String nao pode ser alterada"),
        ('Object o = {}; escrever(o["x"]);', "chave 'x' nao existe"),
        ("Object o = {}; o[0] = 1;", "chave de objeto deve ser String"),
        ("Object o = {1: 2};", "chave de objeto deve ser String"),
        ("Int n = 5; escrever(n[0]);", "Int nao aceita acesso por indice"),
        ("escrever(nulo[0]);", "Void nao aceita"),
        ("classe P { } P p = P(); escrever(p[0]);", "P nao aceita"),
        ("constante Array a = [1]; a[0] = 2;", "'a' e constante"),
        ('constante Object o = {"l": [1]}; o["l"][0] = 2;', "'o' e constante"),
        ("constante Array a = [1]; funcao f() { a[0] = 2; } f();", "'a' e constante"),
        ("x[0] = 1;", "'x' nao definida"),
        ("pi = 3;", "'pi' nao declarada"),
    ],
)
def test_uso_errado_da_erro_claro(codigo, mensagem):
    ast = parse(codigo)
    assert ast is not None, codigo
    with pytest.raises(GuruDevError, match=mensagem):
        Interpreter().interpretar(ast)


@pytest.mark.parametrize("chave", ["__metodos__", "__ambiente__", "m"])
def test_definicao_de_classe_nao_e_exposta_por_indice(chave):
    """A classe e um dicionario interno; o programa nao pode abri-lo."""
    for uso in (f'escrever(A["{chave}"]);', f'A["{chave}"] = 1;'):
        with pytest.raises(GuruDevError, match="classe nao aceita"):
            Interpreter().interpretar(parse("classe A { funcao m() { } } " + uso))


def test_objeto_com_nome_interno_nao_vira_classe():
    codigo = (
        "classe A { funcao m() { return 7; } }"
        ' Object o = {"__ambiente__": 5}; o.f = A.m; Int r = o.f();'
    )
    interp = Interpreter()
    interp.interpretar(parse(codigo))
    assert interp.env.get("r") == 7


def test_indice_dentro_da_compensacao(capsys):
    codigo = """
$$bloco$$
¡codigo!
Array a = [1, 2];
escrever(a[9]);
!/codigo!
$$compensacao$$
$$erro]
escrever(a[1]);
$$/erro$$
$$/compensacao$$
$$/bloco$$
"""
    assert _saida(codigo, capsys) == ["2"]


def test_erro_generico_da_nativa_guarda_a_causa():
    with pytest.raises(GuruDevError, match="argumento invalido") as erro:
        nativas.Builtins.seno(float("inf"))
    assert isinstance(erro.value.__cause__, ValueError)
