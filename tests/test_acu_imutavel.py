"""ACU torna imutavel o que se alcanca pelo nome declarado (LING-03c)."""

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
    protegido.interpretar(parse(f"ACU.Array a = {antes};"))
    if altera:
        with pytest.raises(GuruDevError, match=r"'a' imutavel \(ACU\)"):
            protegido.interpretar(parse(chamada))
    else:
        protegido.interpretar(parse(chamada))
    assert protegido.env.get("a") == antes


@pytest.mark.parametrize(
    "declaracao, alteracao",
    [
        ("ACU.D k = D();", 'k.nome = "b";'),
        ("ACU.D k = D();", "k.nova = 1;"),
        ("ACU.D k = D();", "k.xs.adicionar(2);"),
        ("ACU.D k = D();", "k.xs[0] = 2;"),
        ('ACU.Object k = {"xs": [1]};', 'k["xs"].adicionar(2);'),
        ('ACU.Object k = {"xs": [1]};', "k.xs.limpar();"),
        ('ACU.Object k = {"xs": [1]};', "k.novo = 1;"),
        ("ACU.Array k = [[1], [2]];", "k[0].pop();"),
        ("ACU.Array k = [D()];", "k[0].xs.ordenar();"),
        ("ACU.Array k = [1];", "Array o = k.ordenar();"),
        ("ACU.Array k = [1];", "funcao f() { k.adicionar(2); } f();"),
    ],
)
def test_alteracao_por_qualquer_caminho_e_recusada(declaracao, alteracao):
    interp = _executar(declaracao)
    valor = interp.env.get("k")
    antes = copy.deepcopy(getattr(valor, "atributos", valor))
    with pytest.raises(GuruDevError, match=r"'k' imutavel \(ACU\)"):
        interp.interpretar(parse(alteracao))
    assert repr(getattr(valor, "atributos", valor)) == repr(antes)


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        (
            "ACU.Array k = [2, 1]; escrever(k.tamanho(), k[0], k.contem(1));",
            "2 2 verdadeiro",
        ),
        (
            "ACU.Array k = [2, 1]; Array c = k.copiar(); c.ordenar();"
            " escrever(c[0], k[0]);",
            "1 2",
        ),
        ("ACU.D k = D(); escrever(k.nome, k.eu().nome, k.xs.primeiro());", "a a 1"),
        (
            'Array a = [1]; a.adicionar(2); D d = D(); d.nome = "z";'
            " escrever(a[1], d.nome);",
            "2 z",
        ),
        (
            "ACU.Array k = [1]; funcao f() { Array k = [5]; k.adicionar(6);"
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
        "ACU.Array k = [1]; Array b = k; b.adicionar(2); Int n = k.tamanho();",
        "ACU.D k = D(); k.crescer(); Int n = k.xs.tamanho();",
    ],
    ids=["outro_nome", "metodo_da_classe"],
)
def test_limite_conhecido_a_protecao_e_do_nome(codigo):
    """Registra o limite atual; muda se a linguagem passar a congelar o valor."""
    assert _executar(codigo).env.get("n") == 2
