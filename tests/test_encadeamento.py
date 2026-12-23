"""Encadeamento de metodos, atributos e indices (PAR-04)."""

import pytest

from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.parser import parse

CLASSES = """
classe Dados {
    Array itens; String nome;
    funcao iniciar(String n) { this.itens = [1, 2]; this.nome = n; }
    funcao eu() { return this; }
}
classe Caixa {
    Dados dados; Array lista;
    funcao iniciar() { this.dados = Dados("ana"); this.lista = []; }
    funcao guardar(Int v) { this.lista.adicionar(v); this.dados.itens[0] = v; }
    funcao renomear(String n) { this.dados.nome = n; }
}
Caixa c = Caixa();
Dados d = Dados("bia");
"""


def _executar(codigo):
    ast = parse(CLASSES + codigo)
    assert ast is not None, codigo
    return Interpreter().interpretar(ast)


CASOS_VALIDOS = {
    "metodos_de_texto": (
        'String t = "  ola  "; escrever(t.trim().maiusculo().substring(0, 2));',
        ["OL"],
    ),
    "metodo_em_literal": (
        'escrever("a,b".dividir(",")[1].maiusculo(), [3, 1].tamanho(),'
        ' {"k": [1, 2]}["k"].tamanho());',
        ["B 2 2"],
    ),
    "metodo_em_chamada_e_parenteses": (
        'funcao f() { return " x "; } String a = "b";'
        ' escrever(f().trim(), (a + "c").maiusculo());',
        ["x BC"],
    ),
    "atributo_depois_de_indice_e_chamada": (
        "Array a = [d]; escrever(a[0].nome, d.eu().nome, c.dados.nome);",
        ["bia bia ana"],
    ),
    "precedencia": (
        'String t = "ab"; Array a = [2]; escrever(!t.trim().vazio(),'
        " -a.primeiro() + a.copiar().primeiro() * 3, 1 + t.trim().tamanho());",
        ["verdadeiro 4 3"],
    ),
    "altera_por_caminho": (
        'Array a = [d]; a[0].nome = "x"; c.dados.nome = "y"; d.eu().itens[1] = 9;'
        " escrever(d.nome, c.dados.nome, d.itens[1]);",
        ["x y 9"],
    ),
    "altera_dentro_de_metodo": (
        'c.guardar(7); c.renomear("z");'
        " escrever(c.lista[0], c.dados.itens[0], c.dados.nome);",
        ["7 7 z"],
    ),
    "chamada_encadeada_como_oracao": (
        "Array a = [d]; a[0].itens.adicionar(3); d.eu().eu().itens.adicionar(4);"
        " escrever(tamanho(d.itens));",
        ["4"],
    ),
    "objeto": (
        'Object o = {"p": {"q": 1}}; o.p.q = 5; o["p"].r = 6; escrever(o.p.q, o.p.r);',
        ["5 6"],
    ),
    "em_varias_linhas": (
        'String t = " a ";\nescrever(t\n  .trim()\n  .maiusculo());',
        ["A"],
    ),
    "declaracao_de_tipo_nao_muda": (
        "Dados[] ds = [d]; Dados x = d; escrever(ds[0].nome, x.nome);",
        ["bia bia"],
    ),
}


@pytest.mark.parametrize("codigo, esperado", CASOS_VALIDOS.values(), ids=CASOS_VALIDOS)
def test_uso_correto(codigo, esperado, capsys):
    _executar(codigo)
    assert capsys.readouterr().out.strip().split("\n") == esperado


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ('String t = "a"; t.trim().nada();', "metodo 'nada' nao encontrado em String"),
        ("d.eu().nada();", "metodo 'nada' nao existe na classe 'Dados'"),
        ("escrever(d.eu().nada);", "atributo 'nada' nao existe em 'Dados'"),
        ("d.eu().nome = 5;", "Dados.nome e String, recebeu Int"),
        ('d.nome.x = "a";', "nao e possivel atribuir 'x' em String"),
        ("escrever(d.eu().__class__);", "nao permitido"),
        ("d.eu().__init__();", "nao permitido"),
        ("constante Dados k = d; k.itens[0] = 1;", "'k' e constante"),
        ('constante Array k = [d]; k[0].nome = "a";', "'k' e constante"),
        ('constante Object k = {"a": {}}; k.a.b = 1;', "'k' e constante"),
    ],
)
def test_uso_errado_da_erro_claro(codigo, mensagem):
    with pytest.raises(GuruDevError, match=mensagem):
        _executar(codigo)


@pytest.mark.parametrize("nome", ["__metodos__", "__ambiente__", "__atributos__"])
def test_definicao_interna_da_classe_nao_pode_ser_trocada(nome):
    with pytest.raises(GuruDevError, match="nao permitido"):
        _executar(f"Dados.{nome} = 5;")
