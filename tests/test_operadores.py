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


# --- LING-02: validacao de tipos, divisao por zero, A1/B1/C1, ==/!= ---


@pytest.mark.parametrize(
    "expr",
    [
        '"abc" * 3',
        '3 * "abc"',
        '"ção🙂" * 2147483648',
        "[1, 2] * 3",
        "3 * [1, 2]",
        '"A" - "B"',
        '"A" - 1',
        '3 / ": "',
        '"Area: " % 2',
        "[1] + 2",
        "2 + [1]",
        '2 < "a"',
        '10.0 <= ", tenho "',
        '", tenho " >= 10.0',
        "7.0 > []",
        '-"ABC"',
        "-[1, 2]",
    ],
)
def test_ling02_operadores_recusam_tipos_incompativeis(expr):
    with pytest.raises(GuruDevError):
        _executar(f"Object x = {expr};")


@pytest.mark.parametrize("expr", ["10 / 0", "10 / 0.0", "10 % 0", "3.0 % 0.0"])
def test_ling02_divisao_e_modulo_por_zero_levantam_gurudev_error(expr):
    with pytest.raises(GuruDevError, match="divisao por zero"):
        _executar(f"Float x = {expr};")


def test_ling02_b1_string_concatena_com_qualquer_tipo():
    codigo = """
    String a = "x = " + 10;
    String b = 3.5 + "m";
    String c = "v=" + [1, 2];
    String d = "ok=" + verdadeiro;
    """
    interp = _executar(codigo)
    assert interp.env.get("a") == "x = 10"
    assert interp.env.get("b") == "3.5m"
    assert interp.env.get("c") == "v=[1, 2]"
    assert interp.env.get("d") == "ok=verdadeiro"


def test_ling02_c1_array_mais_array_concatena_sem_mutar():
    codigo = """
    Array a = [1, 2];
    Array b = [3, 4];
    Array c = a + b;
    """
    interp = _executar(codigo)
    assert interp.env.get("a") == [1, 2]
    assert interp.env.get("b") == [3, 4]
    assert interp.env.get("c") == [1, 2, 3, 4]


def test_ling02_comparacao_ordenada_de_strings_e_numeros():
    codigo = """
    Bool s1 = "abc" < "abd";
    Bool s2 = "b" >= "a";
    Bool n1 = 2 < 2.5;
    Bool n2 = 3.0 >= 3;
    """
    interp = _executar(codigo)
    assert interp.env.get("s1") is True
    assert interp.env.get("s2") is True
    assert interp.env.get("n1") is True
    assert interp.env.get("n2") is True


def test_ling02_igualdade_estrita_entre_bool_e_numeros():
    codigo = """
    Bool eq1 = verdadeiro == 1;
    Bool eq2 = falso == 0;
    Bool eq3 = verdadeiro == 1.0;
    Bool eq4 = 1 == verdadeiro;
    Bool ne1 = verdadeiro != 1;
    Bool ne2 = falso != 0;
    Bool eq_num = 1 == 1.0;
    Bool eq_bool = verdadeiro == true;
    Bool eq_arr = [verdadeiro] == [1];
    """
    interp = _executar(codigo)
    assert interp.env.get("eq1") is False
    assert interp.env.get("eq2") is False
    assert interp.env.get("eq3") is False
    assert interp.env.get("eq4") is False
    assert interp.env.get("ne1") is True
    assert interp.env.get("ne2") is True
    assert interp.env.get("eq_num") is True
    assert interp.env.get("eq_bool") is True
    assert interp.env.get("eq_arr") is False
