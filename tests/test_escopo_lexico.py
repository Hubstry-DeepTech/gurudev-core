"""Escopo lexico de funcoes, metodos e valores padrao (LING-03b).

O corpo de uma funcao e seus valores padrao enxergam o ambiente em que ela
foi definida, nunca as variaveis locais de quem a chama.
"""

import pytest

from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.parser import parse


def _saida(codigo, capsys):
    ast = parse(codigo, debug=False)
    assert ast is not None, f"Falha de parse em:\n{codigo}"
    Interpreter().interpretar(ast)
    return capsys.readouterr().out.split()


PRESERVA_CHAMADOR = {
    "funcao": """
        Int t = 0;
        funcao g() { t = 99; }
        funcao h() { Int t = 7; g(); escrever(t); }
        h(); escrever(t);
    """,
    "metodo": """
        Int t = 0;
        classe A { funcao m() { t = 99; } }
        funcao h() { Int t = 7; A a = A(); a.m(); escrever(t); }
        h(); escrever(t);
    """,
    "metodo_pela_classe": """
        Int t = 0;
        classe A { funcao m() { t = 99; } }
        funcao h() { Int t = 7; A.m(); escrever(t); }
        h(); escrever(t);
    """,
    "construtor": """
        Int t = 0;
        classe A { funcao iniciar() { t = 99; } }
        funcao h() { Int t = 7; A a = A(); escrever(t); }
        h(); escrever(t);
    """,
}


@pytest.mark.parametrize("codigo", PRESERVA_CHAMADOR.values(), ids=PRESERVA_CHAMADOR)
def test_variavel_local_do_chamador_e_preservada(codigo, capsys):
    assert _saida(codigo, capsys) == ["7", "99"]


SO_EXISTE_NO_CHAMADOR = {
    "funcao_escreve": """
        funcao g() { t = 99; }
        funcao h() { Int t = 7; g(); }
        h();
    """,
    "funcao_le": """
        funcao g() { escrever(t); }
        funcao h() { Int t = 7; g(); }
        h();
    """,
    "metodo_escreve": """
        classe A { funcao m() { t = 99; } }
        funcao h() { Int t = 7; A a = A(); a.m(); }
        h();
    """,
    "padrao_de_funcao": """
        funcao f(Int a = t) { return a; }
        funcao h() { Int t = 7; escrever(f()); }
        h();
    """,
    "padrao_de_metodo": """
        classe A { funcao m(Int a = t) { return a; } }
        funcao h() { Int t = 7; A x = A(); escrever(x.m()); }
        h();
    """,
    "valor_inicial_de_atributo": """
        classe A { Int v = t; }
        funcao h() { Int t = 7; A x = A(); }
        h();
    """,
}


@pytest.mark.parametrize(
    "codigo", SO_EXISTE_NO_CHAMADOR.values(), ids=SO_EXISTE_NO_CHAMADOR
)
def test_variavel_que_so_existe_no_chamador_e_erro(codigo, capsys):
    with pytest.raises(GuruDevError, match="'t' nao (declarada|definida)"):
        _saida(codigo, capsys)


PADRAO_DA_DEFINICAO = {
    "funcao": """
        Int q = 1;
        funcao f(Int a = q) { return a; }
        funcao h() { Int q = 50; escrever(f()); escrever(q); }
        h();
    """,
    "funcao_isolada_ins": """
        Int q = 1;
        funcao f(Int a = q) { return a; }
        funcao h() { Int q = 50; escrever(INS.f()); escrever(q); }
        h();
    """,
    "metodo": """
        Int q = 1;
        classe A { funcao m(Int a = q) { return a; } }
        funcao h() { Int q = 50; A x = A(); escrever(x.m()); escrever(q); }
        h();
    """,
    "atributo": """
        Int q = 1;
        classe A { Int v = q; }
        funcao h() { Int q = 50; A x = A(); escrever(x.v); escrever(q); }
        h();
    """,
}


@pytest.mark.parametrize(
    "codigo", PADRAO_DA_DEFINICAO.values(), ids=PADRAO_DA_DEFINICAO
)
def test_valor_padrao_vem_da_definicao(codigo, capsys):
    assert _saida(codigo, capsys) == ["1", "50"]


CONTINUA_FUNCIONANDO = {
    "altera_global": (
        """
        Int c = 0;
        funcao inc() { c = c + 1; }
        inc(); inc(); escrever(c);
        """,
        ["2"],
    ),
    "global_declarada_depois": (
        "funcao f() { return k; } Int k = 5; escrever(f());",
        ["5"],
    ),
    "recursao_mutua": (
        """
        funcao par(Int n) { se (n == 0) { return 1; } return impar(n - 1); }
        funcao impar(Int n) { se (n == 0) { return 0; } return par(n - 1); }
        escrever(par(10)); escrever(par(7));
        """,
        ["1", "0"],
    ),
    "funcao_aninhada": (
        """
        funcao externa() {
            Int z = 8;
            funcao interna() { z = z + 1; return z; }
            escrever(interna()); escrever(z);
        }
        externa();
        """,
        ["9", "9"],
    ),
    "metodo_chama_funcao_global": (
        """
        funcao dobro(Int n) { return n * 2; }
        classe A { funcao m() { return dobro(2); } }
        A a = A(); escrever(a.m());
        """,
        ["4"],
    ),
    "copia_abl_usa_o_mesmo_global": (
        """
        Int c = 0;
        classe A { funcao m() { c = c + 1; } }
        A a = A();
        ABL.A b = a;
        b.m(); escrever(c);
        """,
        ["1"],
    ),
}


@pytest.mark.parametrize(
    "codigo, esperado", CONTINUA_FUNCIONANDO.values(), ids=CONTINUA_FUNCIONANDO
)
def test_comportamento_legitimo_continua(codigo, esperado, capsys):
    assert _saida(codigo, capsys) == esperado


def test_erro_em_valor_padrao_restaura_o_ambiente():
    interp = Interpreter()
    interp.interpretar(parse("Int q = 1; funcao f(Int a = nada) { return a; }"))
    ambiente = interp.env
    with pytest.raises(GuruDevError, match="nada"):
        interp.interpretar(parse("f();"))
    assert interp.env is ambiente
