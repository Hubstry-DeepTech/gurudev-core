"""Funcoes como valor: guardar, passar, devolver, mapear() e filtrar()."""

import pytest

from gurudev.erros import GuruDevError
from gurudev.interpreter import Interpreter
from gurudev.parser import parse

BASE = """
funcao dobro(Int x) -> Int { return x * 2; }
funcao par(Int n) -> Bool { return n % 2 == 0; }
funcao somador(Int n) { funcao soma(Int x) { return x + n; } return soma; }
funcao aplica(Funcao f, Int v) { return f(v); }
"""


def _saida(codigo, capsys):
    ast = parse(BASE + codigo)
    assert ast is not None, codigo
    Interpreter().interpretar(ast)
    return capsys.readouterr().out.strip()


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        ("escrever([1, 2, 3].mapear(dobro));", "[2, 4, 6]"),
        ("escrever([1, 2, 3, 4].filtrar(par));", "[2, 4]"),
        ("escrever([1, 2, 3, 4].filtrar(par).mapear(dobro));", "[4, 8]"),
        ("escrever([].mapear(dobro));", "[]"),
        ("escrever([16, 9].mapear(raiz));", "[4.0, 3.0]"),
        ("Array a = [1, 2]; a.mapear(dobro); escrever(a);", "[1, 2]"),
        ("constante Array a = [1]; escrever(a.mapear(dobro));", "[2]"),
        ("Funcao f = dobro; escrever(f(4));", "8"),
        ("constante Funcao f = dobro; escrever(f(4));", "8"),
        ("escrever(aplica(dobro, 5));", "10"),
        ("escrever(aplica(somador(3), 5));", "8"),
        ("escrever([1, 2].mapear(somador(10)));", "[11, 12]"),
        ('Object o = {"f": dobro}; escrever(o.f(5));', "10"),
        ("classe C { Funcao f; } C c = C(); c.f = dobro; escrever(c.f(4));", "8"),
        ("classe C { funcao m(Int x) { return x; } } escrever(C.m(3));", "3"),
        ("escrever(tipo_de(dobro), dobro);", "Funcao <funcao dobro>"),
        ("escrever(dobro == dobro, dobro == par);", "verdadeiro falso"),
        ("Funcao f = dobro; escrever(f == dobro);", "verdadeiro"),
        ("escrever(somador(1) == somador(1));", "falso"),
    ],
)
def test_uso(codigo, esperado, capsys):
    assert _saida(codigo, capsys) == esperado


def test_cada_funcao_devolvida_tem_o_seu_ambiente(capsys):
    codigo = """
    funcao contador() {
        Int c = 0;
        funcao mais() { c = c + 1; return c; }
        return mais;
    }
    Funcao a = contador(); Funcao b = contador();
    a(); a();
    escrever(a(), b());
    """
    assert _saida(codigo, capsys) == "3 1"


def test_copia_abl_da_funcao_mantem_o_ambiente(capsys):
    codigo = """
    Int n = 1;
    funcao ler() { return n; }
    ABL.Funcao f = ler;
    n = 2;
    escrever(f());
    """
    assert _saida(codigo, capsys) == "2"


def test_parametro_vale_mais_que_funcao_de_fora_com_o_mesmo_nome(capsys):
    codigo = "funcao chama(Funcao dobro) { return dobro(9); } escrever(chama(raiz));"
    assert _saida(codigo, capsys) == "3"


def test_variavel_comum_nao_esconde_a_funcao_na_chamada(capsys):
    assert _saida("Int dobro = 3; escrever(dobro, dobro(9));", capsys) == "3 18"


def test_funcao_pode_alterar_a_lista_percorrida(capsys):
    codigo = """
    Array a = [1, 2];
    funcao cresce(Int x) { a.adicionar(x); return x; }
    escrever(a.mapear(cresce), a);
    """
    assert _saida(codigo, capsys) == "[1, 2] [1, 2, 1, 2]"


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("escrever([1].mapear(0));", "espera funcao no argumento 1, recebeu Int"),
        ("escrever([1].mapear(aplica));", "funcao 'aplica' espera 2 argumento"),
        ('escrever(["a"].mapear(dobro));', "tipo incompativel"),
        ("Funcao f = 5;", "variavel 'f' e Funcao, recebeu Int"),
        ("Int f = dobro;", "recebeu Funcao"),
        ("escrever(dobro + 1);", "nao suportado para Funcao e Int"),
        ("escrever(nada);", "variavel 'nada' nao definida"),
        ("Int x = 1; x(2);", "funcao 'x' indefinida"),
        (
            "funcao r(Int x) { return [x].mapear(r); } r(1);",
            "profundidade maxima de recursao excedida",
        ),
        ("funcao q(Int x) { quebra; } escrever([1].mapear(q));", "fora de"),
    ],
)
def test_erros(codigo, mensagem):
    with pytest.raises(GuruDevError, match=mensagem):
        Interpreter().interpretar(parse(BASE + codigo))
