"""Metodos de Object, teto(), piso() e para_json() de instancias."""

import json

import pytest

from gurudev.erros import GuruDevError
from gurudev.interpreter import Interpreter
from gurudev.nativas import ObjectMethods
from gurudev.parser import parse

BASE = """
Object o = {"a": 1, "b": [2]};
classe Pessoa { String nome = "Ana"; Bool ativa = verdadeiro; Pessoa par; }
classe Aluno extends Pessoa { Array notas = [7, 8.5]; }
"""


def _executar(codigo):
    ast = parse(BASE + codigo)
    assert ast is not None, codigo
    return Interpreter().interpretar(ast)


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        ("escrever(o.chaves(), o.valores());", "['a', 'b'] [1, [2]]"),
        ('escrever(o.tem_chave("a"), o.tem_chave("z"));', "verdadeiro falso"),
        ('escrever(o.obter("a"), o.obter("z"), o.obter("z", 9));', "1 nulo 9"),
        ('o.remover("a"); o.remover("z"); escrever(o);', "{'b': [2]}"),
        ("escrever(o.tamanho(), o.vazio());", "2 falso"),
        ("o.limpar(); escrever(o, o.vazio());", "{} verdadeiro"),
        # a copia e outro objeto; os valores de dentro sao os mesmos, como em Array
        (
            'Object c = o.copiar(); c.a = 5; c["b"].adicionar(3); escrever(o, c);',
            "{'a': 1, 'b': [2, 3]} {'a': 5, 'b': [2, 3]}",
        ),
        ("o.chaves().limpar(); escrever(o.tamanho());", "2"),
        # dado com nome de metodo nao atrapalha a chamada; funcao guardada vale
        ('Object d = {"tamanho": 50}; escrever(d.tamanho, d.tamanho());', "50 1"),
        (
            "funcao f() { return 7; } "
            'Object d = {"tamanho": f}; escrever(d.tamanho());',
            "7",
        ),
        (
            'Int soma = 0; Object p = {"x": 2, "y": 3}; '
            "para (Int i = 0; i < p.tamanho(); i = i + 1) "
            "{ soma = soma + p.valores()[i]; } escrever(soma);",
            "5",
        ),
        ("escrever(teto(2.1), teto(-2.1), teto(3));", "3 -2 3"),
        ("escrever(piso(2.9), piso(-2.1), piso(3));", "2 -3 3"),
        ("Int x = teto(5 / 2); escrever(tipo_de(x), x);", "Int 3"),
        # texto lido de volta e um Object comum, nao uma instancia
        (
            "Object v = de_json(para_json(Pessoa())); escrever(tipo_de(v), v.nome);",
            "Object Ana",
        ),
    ],
)
def test_uso(codigo, esperado, capsys):
    _executar(codigo)
    assert capsys.readouterr().out == esperado + "\n"


def test_itens(capsys):
    _executar("escrever(o.itens());")
    assert capsys.readouterr().out == "[['a', 1], ['b', [2]]]\n"


def test_para_json_de_instancia(capsys):
    _executar("Aluno a = Aluno(); a.par = Pessoa(); escrever(para_json([a]));")
    assert json.loads(capsys.readouterr().out) == [
        {
            "__classe__": "Aluno",
            "nome": "Ana",
            "ativa": True,
            "par": {
                "__classe__": "Pessoa",
                "nome": "Ana",
                "ativa": True,
                "par": None,
            },
            "notas": [7, 8.5],
        }
    ]


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("o.remover(1);", "remover.. espera String no argumento 1, recebeu Int"),
        ("o.chaves(1);", "chaves.. espera 0 argumento"),
        ("o.voar();", "metodo 'voar' nao encontrado"),
        ("Pessoa.chaves();", "metodo 'chaves' nao encontrado"),
        ("Pessoa.limpar();", "metodo 'limpar' nao encontrado"),
        ('teto("2");', "teto.. espera numero"),
        ("piso(verdadeiro);", "piso.. espera numero"),
        ("teto(potencia(10, 308) * 10);", "teto.* valor grande demais"),
        ("Pessoa p = Pessoa(); p.par = p; para_json(p);", "estrutura circular"),
        ("para_json(Pessoa);", "nao pode ser convertido para JSON"),
        ("para_json(teto);", "nao pode ser convertido para JSON"),
    ],
)
def test_erros(codigo, mensagem):
    with pytest.raises(GuruDevError, match=mensagem):
        _executar(codigo)


ARGUMENTOS = {"tem_chave": '"a"', "obter": '"a"', "remover": '"a"'}


@pytest.mark.parametrize("metodo", sorted(ObjectMethods._METHODS))
def test_constante_recusa_exatamente_os_metodos_que_alteram(metodo):
    chamada = f"k.{metodo}({ARGUMENTOS.get(metodo, '')});"
    livre = _executar('Object k = {"a": 1}; ' + chamada)
    altera = livre.env.get("k") != {"a": 1}
    assert altera == (metodo in ObjectMethods.MUTADORES)
    protegida = 'constante Object k = {"a": 1}; ' + chamada
    if altera:
        with pytest.raises(GuruDevError, match="'k' e constante"):
            _executar(protegida)
    else:
        _executar(protegida)
