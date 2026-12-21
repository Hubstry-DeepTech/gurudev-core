"""Testes de operadores logicos (curto-circuito) e separacao Bool vs Int (LING-01)."""

import pytest

from gurudev.interpreter import GuruDevError, Interpreter, _eh_numero
from gurudev.parser import parse


def _executar(codigo):
    ast = parse(codigo, debug=False)
    assert ast is not None, f"Falha de parse em:\n{codigo}"
    interp = Interpreter()
    interp.interpretar(ast)
    return interp


def test_eh_numero_exclui_bool():
    assert _eh_numero(0) is True
    assert _eh_numero(42) is True
    assert _eh_numero(3.14) is True
    assert _eh_numero(True) is False
    assert _eh_numero(False) is False
    assert _eh_numero("1") is False
    assert _eh_numero(None) is False
    assert _eh_numero([]) is False


def test_curto_circuito_e_nao_avalia_direita_quando_falso():
    interp = _executar("Bool r = falso && (1 / 0 == 0);")
    assert interp.env.get("r") is False


def test_curto_circuito_ou_nao_avalia_direita_quando_verdadeiro():
    interp = _executar("Bool r = verdadeiro || (1 / 0 == 0);")
    assert interp.env.get("r") is True


def test_curto_circuito_nao_dispara_efeito_colateral_na_direita(capsys):
    codigo = """
    funcao marcar() {
        escrever("chamou");
        return verdadeiro;
    }
    Bool a = falso && marcar();
    Bool b = verdadeiro || marcar();
    """
    interp = _executar(codigo)
    assert interp.env.get("a") is False
    assert interp.env.get("b") is True
    assert capsys.readouterr().out == ""


def test_curto_circuito_avalia_direita_quando_necessario_e_retorna_bool(capsys):
    codigo = """
    funcao contar() {
        escrever("chamou");
        return 7;
    }
    Bool a = verdadeiro && contar();
    Bool b = falso || contar();
    Bool c = verdadeiro && falso;
    Bool d = falso || falso;
    """
    interp = _executar(codigo)
    assert interp.env.get("a") is True
    assert interp.env.get("b") is True
    assert interp.env.get("c") is False
    assert interp.env.get("d") is False
    assert capsys.readouterr().out.splitlines() == ["chamou", "chamou"]


def test_laco_com_comparacao_int_bool_recusado():
    with pytest.raises(GuruDevError):
        _executar("Int i = 0; enquanto (i < true) { i = i + 1; }")


@pytest.mark.parametrize(
    "expr",
    [
        "verdadeiro + 1",
        "1 + falso",
        "verdadeiro + verdadeiro",
        "verdadeiro - 1",
        "1 - falso",
        "verdadeiro * 2",
        "2 * falso",
        "verdadeiro / 1",
        "1 / verdadeiro",
        "verdadeiro % 2",
        "2 % verdadeiro",
        "-verdadeiro",
        "-falso",
        "0 < verdadeiro",
        "verdadeiro > 0",
        "falso <= 1",
        "1 >= verdadeiro",
        "falso < verdadeiro",
    ],
)
def test_operadores_aritmeticos_e_ordenados_recusam_bool(expr):
    with pytest.raises(GuruDevError):
        _executar(f"Int x = {expr};")


def test_operacoes_validas_com_bool_e_numeros_permanecem_funcionais():
    codigo = """
    String s1 = "flag=" + verdadeiro;
    String s2 = falso + "!";
    Int soma = 2 + 3;
    Float sub = 5.5 - 2;
    Int neg = -5;
    Bool n1 = !verdadeiro;
    Bool n2 = !falso;
    Bool cmp = 1 < 2 && 3 >= 3;
    """
    interp = _executar(codigo)
    assert interp.env.get("s1") == "flag=verdadeiro"
    assert interp.env.get("s2") == "falso!"
    assert interp.env.get("soma") == 5
    assert interp.env.get("sub") == 3.5
    assert interp.env.get("neg") == -5
    assert interp.env.get("n1") is False
    assert interp.env.get("n2") is True
    assert interp.env.get("cmp") is True
