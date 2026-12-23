"""`constante` protege o nome declarado; `ACU` apenas atribui (LING-03c)."""

import copy

import pytest

from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.nativas import ArrayMethods
from gurudev.parser import parse

CLASSE = """
classe D { Array xs; String nome;
    funcao iniciar() { this.xs = [1]; this.nome = "a"; }
    funcao eu() { return this; }
    funcao crescer() { this.xs.adicionar(2); }
}
"""

# argumento valido para cada metodo que exige um
ARGUMENTOS = {
    "adicionar": "9",
    "push": "9",
    "remover": "3",
    "inserir": "0, 9",
    "contem": "1",
    "indice": "1",
    "fatia": "1",
}
SEM_USO_NA_LINGUAGEM = {"mapear", "filtrar"}  # ainda nao recebem funcao GuruDev
METODOS = sorted(set(ArrayMethods._METHODS) - SEM_USO_NA_LINGUAGEM)


def _executar(codigo):
    ast = parse(CLASSE + codigo)
    assert ast is not None, codigo
    return Interpreter().interpretar(ast)


@pytest.mark.parametrize("metodo", METODOS)
def test_lista_de_mutadores_corresponde_ao_que_altera(metodo):
    """Um metodo novo que altere a lista precisa entrar em MUTADORES."""
    chamada = f"a.{metodo}({ARGUMENTOS.get(metodo, '')});"
    antes = [3, 1, 2]
    livre = _executar(f"Array a = {antes}; {chamada}")
    altera = livre.env.get("a") != antes
    assert altera == (metodo in ArrayMethods.MUTADORES)

    protegido = Interpreter()
    protegido.interpretar(parse(f"constante Array a = {antes};"))
    if altera:
        with pytest.raises(GuruDevError, match="'a' e constante"):
            protegido.interpretar(parse(chamada))
    else:
        protegido.interpretar(parse(chamada))
    assert protegido.env.get("a") == antes


@pytest.mark.parametrize(
    "declaracao, alteracao",
    [
        ("constante D k = D();", 'k.nome = "b";'),
        ("constante D k = D();", "k.nova = 1;"),
        ("constante D k = D();", "k.xs.adicionar(2);"),
        ("constante D k = D();", "k.xs[0] = 2;"),
        ('constante Object k = {"xs": [1]};', 'k["xs"].adicionar(2);'),
        ('constante Object k = {"xs": [1]};', "k.xs.limpar();"),
        ('constante Object k = {"xs": [1]};', "k.novo = 1;"),
        ("constante Array k = [[1], [2]];", "k[0].pop();"),
        ("constante Array k = [D()];", "k[0].xs.ordenar();"),
        ("constante Array k = [1];", "Array o = k.ordenar();"),
        ("constante Array k = [1];", "funcao f() { k.adicionar(2); } f();"),
    ],
)
def test_alteracao_por_qualquer_caminho_e_recusada(declaracao, alteracao):
    interp = _executar(declaracao)
    valor = interp.env.get("k")
    antes = copy.deepcopy(getattr(valor, "atributos", valor))
    with pytest.raises(GuruDevError, match="'k' e constante"):
        interp.interpretar(parse(alteracao))
    assert repr(getattr(valor, "atributos", valor)) == repr(antes)


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        (
            "constante Array k = [2, 1]; escrever(k.tamanho(), k[0], k.contem(1));",
            "2 2 verdadeiro",
        ),
        (
            "constante Array k = [2, 1]; Array c = k.copiar(); c.ordenar();"
            " escrever(c[0], k[0]);",
            "1 2",
        ),
        (
            "constante D k = D(); escrever(k.nome, k.eu().nome, k.xs.primeiro());",
            "a a 1",
        ),
        (
            'Array a = [1]; a.adicionar(2); D d = D(); d.nome = "z";'
            " escrever(a[1], d.nome);",
            "2 z",
        ),
        (
            "constante Array k = [1]; funcao f() { Array k = [5]; k.adicionar(6);"
            " return k.tamanho(); } escrever(f(), k.tamanho());",
            "2 1",
        ),
    ],
)
def test_leitura_e_variaveis_comuns_continuam(codigo, esperado, capsys):
    _executar(codigo)
    assert capsys.readouterr().out.strip() == esperado


@pytest.mark.parametrize(
    "codigo",
    [
        "constante Array k = [1]; Array b = k; b.adicionar(2); Int n = k.tamanho();",
        "constante D k = D(); k.crescer(); Int n = k.xs.tamanho();",
    ],
    ids=["outro_nome", "metodo_da_classe"],
)
def test_limite_conhecido_a_protecao_e_do_nome(codigo):
    """Registra o limite atual; muda se a linguagem passar a congelar o valor."""
    assert _executar(codigo).env.get("n") == 2


@pytest.mark.parametrize(
    "codigo",
    [
        "constante Int x = 1; x = 2;",
        "constante Int x = 1; ACU.x = 2;",
        "constante Int x = 1; Int x = 2;",
        "constante Int x = 1; constante Int x = 2;",
        "constante Int x = 1; funcao f() { x = 2; } f();",
        "para (constante Int x = 0; x < 2; x = x + 1) { }",
    ],
)
def test_constante_nao_pode_ser_reatribuida(codigo):
    with pytest.raises(GuruDevError, match="'x' e constante e nao pode mudar"):
        _executar(codigo)


def test_constante_confere_o_tipo_e_exige_valor():
    with pytest.raises(GuruDevError, match="variavel 'x' e Int, recebeu String"):
        _executar('constante Int x = "a";')
    assert parse("constante Int x;") is None


def test_constante_em_bloco_nova_a_cada_volta_e_depois_de_se(capsys):
    _executar(
        "Int s = 0; para (Int i = 0; i < 3; i = i + 1)"
        " { constante Int d = i * 2; s = s + d; }"
        " se (s == 6) { escrever(s); } constante Int fim = 1; escrever(fim);"
    )
    assert capsys.readouterr().out.split() == ["6", "1"]


def test_constante_em_atributo_e_recusada_em_vez_de_ignorada():
    with pytest.raises(GuruDevError, match="atributo constante ainda nao e suportado"):
        _executar("classe A { constante Int v = 1; }")


def test_acu_atribui_como_no_whitepaper(capsys):
    """Laco do deck da Artemisia, reduzido ao uso de ACU como objeto direto."""
    _executar("""
        funcao calcularMediaPonderada(Array precos, Array pesos) -> Float {
            Float soma = 0.0;
            for (Int i = 0; i < precos.tamanho(); i = i + 1) {
                ACU.soma = soma + (precos[i] * pesos[i]); // ACU para atribuicao
            }
            return soma;
        }
        escrever(calcularMediaPonderada([10, 20], [0.5, 0.25]));
        """)
    assert capsys.readouterr().out.strip() == "10"


def test_acu_na_declaracao_cria_variavel_comum():
    interp = _executar("ACU.Array k = [1]; k.adicionar(2); ACU.Int x = 1; x = 2;")
    assert interp.env.get("k") == [1, 2]
    assert interp.env.get("x") == 2


def test_acu_continua_conferindo_tipo():
    with pytest.raises(GuruDevError, match="recebeu String"):
        _executar('Int x = 1; ACU.x = "a";')
