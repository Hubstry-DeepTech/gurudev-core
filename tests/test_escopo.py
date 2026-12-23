"""Testes de semantica de escopos, cadeia Ambiente.set() e constantes (LING-03)."""

import pytest

from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.parser import parse


def _executar(codigo):
    ast = parse(codigo, debug=False)
    assert ast is not None, f"Falha de parse em:\n{codigo}"
    interp = Interpreter()
    interp.interpretar(ast)
    return interp


def test_atribuicao_sem_declaracao_levanta_erro():
    with pytest.raises(GuruDevError, match="nao declarada"):
        _executar("nao_declarada = 42;")


def test_atribuicao_atualiza_variavel_no_escopo_pai():
    codigo = """
    Int x = 1;
    funcao alterar() {
        x = 2;
    }
    alterar();
    """
    interp = _executar(codigo)
    assert interp.env.get("x") == 2


def test_declaracao_em_escopo_filho_faz_shadowing_sem_alterar_pai():
    codigo = """
    Int x = 1;
    funcao sombra() {
        Int x = 99;
    }
    sombra();
    """
    interp = _executar(codigo)
    assert interp.env.get("x") == 1


def test_constante_no_escopo_pai_bloqueia_atribuicao_em_funcao():
    codigo = """
    constante Int x = 1;
    funcao f() {
        x = 2;
    }
    f();
    """
    with pytest.raises(GuruDevError, match="constante"):
        _executar(codigo)


def test_constante_no_mesmo_escopo_bloqueia_redeclaracao():
    with pytest.raises(GuruDevError, match="constante"):
        _executar("constante Int x = 1; Int x = 2;")


def test_decisao_1b_caso_gramatical_cria_vinculo_e_respeita_acu_dat_abl():
    interp = _executar("DAT.resultado = 42; Array orig = [1, 2]; ABL.copia = orig;")
    assert interp.env.get("resultado") == 42
    assert interp.recipients.get("resultado") == 42
    assert interp.env.get("copia") == [1, 2]
    assert interp.env.get("copia") is not interp.env.get("orig")

    interp = _executar("ACU.x = 10; ACU.x = 20;")
    assert interp.env.get("x") == 20


def test_escopo_de_bloco_se_nao_vaza_variavel_mas_atualiza_pai():
    codigo = """
    Int fora = 0;
    se (verdadeiro) {
        Int dentro = 10;
        fora = dentro;
    }
    """
    interp = _executar(codigo)
    assert interp.env.get("fora") == 10
    with pytest.raises(GuruDevError, match="nao definida"):
        interp.env.get("dentro")

    with pytest.raises(GuruDevError, match="nao definida"):
        _executar("se (falso) { Int a = 1; } senao { Int b = 2; } escrever(b);")


def test_escopo_de_bloco_enquanto_nao_vaza_variavel():
    codigo = """
    Int n = 0;
    Int soma = 0;
    enquanto (n < 3) {
        ACU.Int passo = n + 1;
        soma = soma + passo;
        n = n + 1;
    }
    """
    interp = _executar(codigo)
    assert interp.env.get("soma") == 6
    with pytest.raises(GuruDevError, match="nao definida"):
        interp.env.get("passo")


def test_escopo_de_bloco_para_isola_inicializacao_e_corpo():
    with pytest.raises(GuruDevError, match="nao definida"):
        _executar("para (Int i = 0; i < 3; i = i + 1) {} escrever(i);")

    codigo = """
    Int soma = 0;
    para (Int i = 0; i < 4; i = i + 1) {
        ACU.Int dobro = i * 2;
        soma = soma + dobro;
    }
    """
    interp = _executar(codigo)
    assert interp.env.get("soma") == 12
    with pytest.raises(GuruDevError, match="nao definida"):
        interp.env.get("i")
    with pytest.raises(GuruDevError, match="nao definida"):
        interp.env.get("dobro")


def test_escopo_de_bloco_para_cada_nao_vaza_variavel():
    codigo = """
    Array nums = [1, 2, 3];
    Int soma = 0;
    for (Int item : nums) {
        soma = soma + item;
    }
    """
    interp = _executar(codigo)
    assert interp.env.get("soma") == 6
    with pytest.raises(GuruDevError, match="nao definida"):
        interp.env.get("item")


def test_decl_registra_tipo_no_ambiente():
    interp = _executar('Int n = 10; String s = "ok";')
    assert interp.env.tipos["n"] == "Int"
    assert interp.env.tipos["s"] == "String"
