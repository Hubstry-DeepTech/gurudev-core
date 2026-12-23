"""Defeitos pequenos anotados no fechamento do beta (DEF-01)."""

import pytest

from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.parser import parse


def _saida(codigo, capsys):
    ast = parse(codigo)
    assert ast is not None, codigo
    Interpreter().interpretar(ast)
    return capsys.readouterr().out.strip()


# ------------------------------------------------ valores dentro de colecoes


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        ("escrever([verdadeiro, nulo, falso]);", "[verdadeiro, nulo, falso]"),
        ('escrever(["a", 1, 2.0, [nulo]]);', "['a', 1, 2.0, [nulo]]"),
        ('escrever({"a": [verdadeiro], "b": nulo});', "{'a': [verdadeiro], 'b': nulo}"),
        ("escrever([], {});", "[] {}"),
        ('escrever("x" + [verdadeiro]);', "x[verdadeiro]"),
        ("escrever(converter_string([nulo]));", "[nulo]"),
        ("escrever(converter_string(2.0));", "2.0"),
        (
            "classe P { Bool ok = verdadeiro; Array xs; } P p = P(); escrever(p, [p]);",
            "<P {ok=verdadeiro, xs=nulo}> [<P {ok=verdadeiro, xs=nulo}>]",
        ),
        ("classe P { } escrever([P]);", "[<classe P>]"),
        ("Array a = [1]; a.adicionar(a); escrever(a);", "[1, ...]"),
        ('Object o = {}; o["eu"] = [o]; escrever(o);', "{'eu': [...]}"),
        ("Array a = [1]; escrever([a, a]);", "[[1], [1]]"),
    ],
)
def test_colecao_mostra_valores_da_linguagem(codigo, esperado, capsys):
    assert _saida(codigo, capsys) == esperado


# ------------------------------------------------ busca em lista


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        ("[1, 0].contem(verdadeiro)", "falso"),
        ("[verdadeiro].contem(1)", "falso"),
        ("[verdadeiro].contem(verdadeiro)", "verdadeiro"),
        ("[1].contem(1.0)", "verdadeiro"),
        ("[[1]].contem([verdadeiro])", "falso"),
        ("[1, verdadeiro].indice(verdadeiro)", "1"),
        ('[nulo, "a"].indice("a")', "1"),
    ],
)
def test_busca_segue_a_igualdade_da_linguagem(codigo, esperado, capsys):
    assert _saida(f"escrever({codigo});", capsys) == esperado


def test_remover_tira_so_o_primeiro_igual(capsys):
    codigo = "Array a = [1, verdadeiro, 1, verdadeiro]; a.remover(verdadeiro);"
    assert _saida(codigo + " escrever(a);", capsys) == "[1, 1, verdadeiro]"


def test_indice_ausente_continua_erro():
    with pytest.raises(GuruDevError, match="nao encontrado"):
        Interpreter().interpretar(parse("Int n = [1].indice(verdadeiro);"))


# ------------------------------------------------ tipos de classe


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("Fantasma f = 5;", "tipo 'Fantasma' nao existe: variavel 'f'"),
        ("Fantasma f; f = 5;", "tipo 'Fantasma' nao existe: variavel 'f'"),
        (
            "funcao g(Fantasma f) { } g(1);",
            "tipo 'Fantasma' nao existe: parametro 'f' de 'g'",
        ),
        (
            "funcao g() -> Fantasma { return 1; } g();",
            "tipo 'Fantasma' nao existe: retorno de 'g'",
        ),
        (
            "classe A { Fantasma v = 1; } A a = A();",
            "tipo 'Fantasma' nao existe: A.v",
        ),
    ],
)
def test_tipo_inexistente_e_erro(codigo, mensagem):
    with pytest.raises(GuruDevError, match=mensagem):
        Interpreter().interpretar(parse(codigo))


@pytest.mark.parametrize(
    "codigo",
    [
        # o chamador tem outra classe P: ela nao serve onde se pede a P global
        "classe P { } funcao usa(P p) { }"
        " funcao h() { classe P { } P x = P(); usa(x); } h();",
        "classe P { } classe C { P p; } C c = C();"
        " funcao h() { classe P { } c.p = P(); } h();",
        "classe P { } P g = P(); funcao h() { classe P { } g = P(); } h();",
    ],
    ids=["parametro", "atributo", "variavel"],
)
def test_classe_de_mesmo_nome_em_outro_lugar_e_outro_tipo(codigo):
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        Interpreter().interpretar(parse(codigo))


@pytest.mark.parametrize(
    "codigo",
    [
        # o tipo e procurado onde a funcao foi escrita, nao em quem a chama
        "classe P { } funcao cria() -> P { return P(); }"
        " funcao h() { classe P { } Object x = cria(); } h();",
        "funcao fora() { classe Q { } funcao cria() -> Q { return Q(); }"
        " funcao usa(Q q) { } usa(cria()); } fora();",
        "classe A { B b; } classe B { } A a = A(); a.b = B();",
        "classe No { No prox; } No n = No(); n.prox = No();",
        "classe P { } P a = P(); ABL.P b = a; P c = b;",
        "classe P { } P[] ps = [P()];",
        "classe P { } P p = nulo;",
    ],
    ids=["retorno", "local", "adiante", "recursivo", "copia", "composto", "nulo"],
)
def test_uso_legitimo_de_tipo_de_classe(codigo):
    Interpreter().interpretar(parse(codigo))
