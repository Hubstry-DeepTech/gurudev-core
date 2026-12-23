"""Heranca (extends), super e interfaces (implements)."""

import pytest

from gurudev.erros import GuruDevError
from gurudev.interpreter import Interpreter
from gurudev.parser import parse

BASE = """
classe Animal {
    String nome = "?";
    funcao iniciar(String n) { this.nome = n; }
    funcao falar() { return "..."; }
    funcao ola() { return this.nome + ": " + this.falar(); }
}
classe Cao extends Animal {
    Int patas = 4;
    funcao falar() { return "au" + super.falar(); }
}
classe Filhote extends Cao {
    Int idade;
    funcao iniciar(String n, Int i) { super.iniciar(n + "inho"); this.idade = i; }
    funcao falar() { return "auu " + super.falar(); }
}
classe Forma { funcao area() { } funcao escalar(Int k) { } }
"""


def _executar(codigo):
    ast = parse(BASE + codigo)
    assert ast is not None, codigo
    return Interpreter().interpretar(ast)


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        # construtor, atributos e metodos herdados; this chama a versao da filha
        ('Cao c = Cao("Rex"); escrever(c.ola(), c.patas);', "Rex: au... 4"),
        ('escrever(Cao("Rex"));', "<Cao {nome='Rex', patas=4}>"),
        # super em tres niveis parte da classe que declarou o metodo
        ('Filhote f = Filhote("Rex", 2); escrever(f.ola());', "Rexinho: auu au..."),
        ('escrever(Animal("a").falar());', "..."),
        # onde se pede a mae, a filha serve
        ('Animal a = Filhote("R", 1); escrever(tipo_de(a));', "Filhote"),
        (
            'funcao f(Animal a) -> Animal { return a; } escrever(f(Cao("x")).nome);',
            "x",
        ),
        # copia
        (
            'Cao c = Cao("a"); ABL.Cao d = c; d.nome = "b"; escrever(c.nome, d.ola());',
            "a b: au...",
        ),
        # mesmo tipo, outro valor inicial
        (
            "classe A { Int x = 1; } classe B extends A { Int x = 2; } "
            "escrever(A().x, B().x);",
            "1 2",
        ),
        # cada instancia tem a propria lista herdada
        (
            "classe A { Array l = []; } classe B extends A { } "
            "B p = B(); B q = B(); p.l.adicionar(1); escrever(p.l, q.l);",
            "[1] []",
        ),
        # metodo herdado enxerga o lugar onde a mae foi definida
        (
            "Int g = 1; classe A { funcao v() { return g; } } "
            "funcao fab() { Int g = 5; classe B extends A { } return B(); } "
            "escrever(fab().v());",
            "1",
        ),
        # super dentro de funcao interna
        (
            "classe A { funcao f(Int n) { return n; } } "
            "classe B extends A { funcao f(Int n) { "
            "funcao g(Int k) { return super.f(k) + 1; } return [n].mapear(g); } } "
            "escrever(B().f(1));",
            "[2]",
        ),
        # metodo herdado chamado pela classe
        (
            "classe A { funcao d(Int x) { return x * 2; } } classe B extends A { } "
            "escrever(B.d(2), [1].mapear(B.d));",
            "4 [2]",
        ),
        # variavel do programa chamada super continua valendo
        (
            'funcao d(Int x) { return x * 2; } Object super = {"f": d}; '
            "escrever(super.f(2));",
            "4",
        ),
        # interface: metodo proprio, metodo herdado e uso como tipo
        (
            "classe M { funcao area() { return 4; } } "
            "classe Q extends M implements Forma { "
            "funcao escalar(Int k, Int extra = 0) { return k + extra; } } "
            "funcao u(Forma f) { return f.area() + f.escalar(3); } escrever(u(Q()));",
            "7",
        ),
        # a filha de quem implementa tambem serve
        (
            "classe Q implements Forma { funcao area() { return 1; } "
            "funcao escalar(Int k) { return k; } } classe R extends Q { } "
            "Forma f = R(); escrever(f.area());",
            "1",
        ),
    ],
)
def test_uso(codigo, esperado, capsys):
    _executar(codigo)
    assert capsys.readouterr().out.strip() == esperado


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("classe A extends B { } classe B { }", "classe mae de 'A' nao existe"),
        ("classe A extends A { }", "classe mae de 'A' nao existe"),
        ("classe A implements Nada { }", "interface de 'A' nao existe"),
        (
            "classe B extends Cao { String patas; }",
            "atributo 'patas' de 'B' tem outro tipo na classe mae 'Cao': Int",
        ),
        ('Cao c = Animal("x");', "variavel 'c' e Cao, recebeu Animal"),
        ('Cao c = Cao("x"); c.nome = 1;', "Cao.nome e String, recebeu Int"),
        ("Cao c = Cao();", "'iniciar' espera 1 argumento"),
        ("Animal a = Animal(super.x());", "'super' so vale em metodo"),
        (
            "classe A { funcao f() { super.f(); } } A a = A(); a.f();",
            "'super' so vale em metodo",
        ),
        (
            "classe A { } classe B extends A { funcao f() { super.g(); } } "
            "B b = B(); b.f();",
            "metodo 'g' nao existe na classe mae 'A'",
        ),
        (
            "classe B extends Cao { funcao f() { return super.patas; } } "
            'B b = B("x"); b.f();',
            "use this.patas",
        ),
        (
            "classe Q implements Forma { funcao area() { } }",
            "nao tem o metodo 'escalar' da interface 'Forma'",
        ),
        (
            "classe Q implements Forma { funcao area() { } funcao escalar() { } }",
            "nao aceita os mesmos argumentos",
        ),
        ('escrever(Cao("x").__mae__);', "nao permitido"),
    ],
)
def test_erros(codigo, mensagem):
    with pytest.raises(GuruDevError, match=mensagem):
        _executar(codigo)


def test_atributo_da_mae_vale_o_tipo_de_onde_ela_foi_escrita():
    """Outra classe de mesmo nome, perto da filha, nao muda o tipo herdado."""
    codigo = """
    classe Peca { } classe Carro { Peca p; }
    funcao teste() {
        classe Peca { } classe Moto extends Carro { }
        Moto m = Moto(); m.p = Peca();
    }
    teste();
    """
    with pytest.raises(GuruDevError, match="Moto.p e Peca"):
        _executar(codigo)
