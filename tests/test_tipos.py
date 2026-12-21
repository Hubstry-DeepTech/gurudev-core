"""Testes do contrato de tipos, aridade e limite de recursao (LING-04)."""

import pytest

from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.parser import parse


def _executar(codigo, **kwargs):
    ast = parse(codigo, debug=False)
    assert ast is not None, f"Falha de parse em:\n{codigo}"
    interp = Interpreter(**kwargs)
    interp.interpretar(ast)
    return interp


# --- Declaracoes e reatribuicoes tipadas (B1 + A1) ---


@pytest.mark.parametrize(
    "codigo",
    [
        'Int x = "texto";',
        "Int x = 3.5;",
        "Int x = verdadeiro;",
        'Float f = "1.5";',
        "Float f = falso;",
        "String s = 123;",
        "Bool b = 1;",
        "Array a = 10;",
        "Void v = 1;",
    ],
)
def test_declaracao_tipo_incompativel_levanta_erro(codigo):
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar(codigo)


def test_int_estrito_e_float_aceita_int_b1():
    interp = _executar("Int i = 10; Float f1 = 10; Float f2 = 2.5;")
    assert interp.env.get("i") == 10
    assert interp.env.get("f1") == 10
    assert interp.env.get("f2") == 2.5

    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar("Int i = 10; i = 2.5;")


def test_reatribuicao_respeita_tipo_declarado_inclusive_em_escopo_pai():
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar('Int x = 1; funcao f() { x = "abc"; } f();')


def test_object_aceita_qualquer_tipo_a1():
    codigo = """
    Object a = 10;
    Object b = "texto";
    Object c = [1, 2];
    Object d = verdadeiro;
    a = "trocou";
    """
    interp = _executar(codigo)
    assert interp.env.get("a") == "trocou"
    assert interp.env.get("b") == "texto"
    assert interp.env.get("c") == [1, 2]
    assert interp.env.get("d") is True


def test_declaracao_sem_inicializador_continua_permitida():
    interp = _executar('Int x; String s; x = 7; s = "ok";')
    assert interp.env.get("x") == 7
    assert interp.env.get("s") == "ok"


# --- Tipos multimodais (C1) ---


@pytest.mark.parametrize(
    "tipo",
    ["Formula", "Temporal", "Imagem", "Audio", "Video", "Tabela", "Grafo"],
)
def test_tipos_multimodais_levantam_erro_explicito_c1(tipo):
    with pytest.raises(GuruDevError, match="ainda nao implementado"):
        _executar(f"{tipo} x;")


# --- Aridade, parametros e retorno ---


def test_aridade_funcao_recusa_faltantes_e_excedentes():
    decl = "funcao soma(Int a, Int b) -> Int { return a + b; }\n"
    with pytest.raises(GuruDevError, match="espera 2 argumento"):
        _executar(decl + "Int r = soma(1);")
    with pytest.raises(GuruDevError, match="espera 2 argumento"):
        _executar(decl + "Int r = soma(1, 2, 3);")
    with pytest.raises(GuruDevError, match="espera 2 argumento"):
        _executar(decl + "Int r = soma();")


def test_aridade_com_parametro_padrao():
    decl = "funcao inc(Int a, Int passo = 1) -> Int { return a + passo; }\n"
    assert _executar(decl + "Int r = inc(5);").env.get("r") == 6
    assert _executar(decl + "Int r = inc(5, 3);").env.get("r") == 8
    with pytest.raises(GuruDevError, match="entre 1 e 2"):
        _executar(decl + "Int r = inc();")
    with pytest.raises(GuruDevError, match="entre 1 e 2"):
        _executar(decl + "Int r = inc(1, 2, 3);")


def test_tipo_de_parametro_e_retorno_validados():
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar('funcao f(Int a) -> Int { return a; } Int r = f("x");')
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar('funcao f(Int a) -> Int { return "oi"; } Int r = f(1);')
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar("funcao f() -> Int { Int x = 1; } Int r = f();")
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar("funcao f() -> Void { return 1; } f();")
    # Void sem retorno funciona normalmente
    _executar("funcao f() -> Void { Int x = 1; } f();")


# --- Tipos de classe de usuario e heranca ---


def test_tipos_de_classe_e_heranca_em_variavel_parametro_e_atributo():
    codigo = """
    classe Animal { String nome; }
    classe Cao extends Animal { }
    classe Carro { String modelo; }

    classe Dono {
        Animal pet;
    }

    funcao acariciar(Animal a) -> Animal {
        return a;
    }

    Cao c = Cao();
    Animal a = acariciar(c);
    Dono d = Dono();
    d.pet = c;
    """
    interp = _executar(codigo)
    assert interp.env.get("a").classe == "Cao"
    assert interp.env.get("d").atributos["pet"].classe == "Cao"

    # Classe incompativel em variavel
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar("classe Pessoa {} classe Carro {} Pessoa p = Carro();")

    # Classe incompativel em atributo
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar(
            "classe Animal {} classe Carro {} "
            "classe Dono { Animal pet; } "
            "Dono d = Dono(); d.pet = Carro();"
        )

    # Classe incompativel em parametro
    with pytest.raises(GuruDevError, match="tipo incompativel"):
        _executar(
            "classe Animal {} classe Carro {} "
            "funcao cuidar(Animal a) {} cuidar(Carro());"
        )

    # Construtor sem iniciar recusa argumentos extras
    with pytest.raises(GuruDevError, match="espera 0 argumentos"):
        _executar("classe Vazia {} Vazia v = Vazia(1);")


# --- Limite de recursao (D1 / F9) ---


def test_recursao_infinita_vira_gurudev_error_d1():
    codigo = """
    funcao loop(Int n) -> Int {
        return loop(n + 1);
    }
    Int r = loop(0);
    """
    with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
        _executar(codigo)


def test_recursao_valida_ate_limite_funciona():
    codigo = """
    funcao contar(Int n) -> Int {
        se (n <= 0) {
            return 0;
        }
        return 1 + contar(n - 1);
    }
    Int r = contar(50);
    """
    assert _executar(codigo).env.get("r") == 50
    with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
        _executar(codigo, max_recursao=20)


def test_recursao_infinita_em_metodo_vira_gurudev_error():
    codigo = """
    classe Rec {
        funcao chamar() -> Int {
            return this.chamar();
        }
    }
    Rec r = Rec();
    Int x = r.chamar();
    """
    with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
        _executar(codigo)
