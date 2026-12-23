"""Biblioteca padrao: uso correto e erro claro para argumento invalido (STD-01)."""

import itertools

import pytest

from gurudev import nativas
from gurudev.instancia import Instancia
from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.parser import parse

NATIVAS = {n: f for n, f in nativas.Builtins.registro().items() if callable(f)}


def _saida(codigo, capsys):
    ast = parse(codigo)
    assert ast is not None, codigo
    Interpreter().interpretar(ast)
    return capsys.readouterr().out.strip()


@pytest.mark.parametrize(
    "expressao, esperado",
    [
        ("raiz(16)", "4"),
        ("raiz(-8, 3)", "-2"),
        ("absoluto(-2.5)", "2.5"),
        ("arredondar(3.14159, 2)", "3.14"),
        ("arredondar(3.7)", "4"),
        ("seno(0)", "0"),
        ("cosseno(0)", "1"),
        ("tangente(0)", "0"),
        ("logaritmo(1)", "0"),
        ("logaritmo(8, 2)", "3"),
        ("potencia(2, 10)", "1024"),
        ("maximo(3, 7.5, 1)", "7.5"),
        ("minimo([3, 1, 2])", "1"),
        ('maximo("b", "a")', "b"),
        ("randint(5, 5)", "5"),
        ('converter_int("42")', "42"),
        ("converter_int(3.9)", "3"),
        ("converter_int(verdadeiro)", "1"),
        ('converter_float("2.5")', "2.5"),
        ("tamanho([1, 2])", "2"),
        ('tamanho(de_json("[1, 2, 3]"))', "3"),
        ('converter_float("inf")', "inf"),
    ],
)
def test_nativa_uso_correto(expressao, esperado, capsys):
    assert _saida(f"escrever({expressao});", capsys) == esperado


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        ('String t = "a,b"; Array p = t.dividir(","); escrever(p.juntar("+"));', "a+b"),
        ('String t = "abcd"; escrever(t.substring(1, 3));', "bc"),
        ('String t = "abcd"; escrever(t.substring(2));', "cd"),
        ('String t = "ab"; escrever(t.repetir(3));', "ababab"),
        ('String t = "ab"; escrever(tamanho(t.repetir(0)));', "0"),
        ('String t = "ab"; escrever(tamanho(t.repetir(500000)));', "1000000"),
        ('String t = "abc"; escrever(t.indice("z"));', "-1"),
        ('Array a = [2, 1.5]; a.ordenar(); escrever(a.juntar(" "));', "1.5 2"),
        ('Array a = [1, 3]; a.inserir(1, 2); escrever(a.juntar(""));', "123"),
        ('Array a = [1, 2, 3]; Array b = a.fatia(1); escrever(b.juntar(""));', "23"),
        ("Array a = [5, 6]; escrever(a.indice(6)); escrever(a.pop());", "1\n6"),
    ],
)
def test_metodo_uso_correto(codigo, esperado, capsys):
    assert _saida(codigo, capsys) == esperado


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("seno();", r"seno\(\) espera 1 argumento\(s\), recebeu 0"),
        ("raiz(1, 2, 3);", r"raiz\(\) espera entre 1 e 2 argumento"),
        ('raiz("a");', r"raiz\(\) espera numero no argumento 1, recebeu String"),
        ("raiz(verdadeiro);", "recebeu Bool"),
        ("raiz(-1);", "indice inteiro impar"),
        ("raiz(1, 0);", "indice nao pode ser zero"),
        ("logaritmo(0);", "maior que zero"),
        ("logaritmo(2, 1);", "diferente de 1"),
        ("potencia(2, 9223372036854775808);", "grande demais"),
        ("randint(2, 1);", "menor ou igual"),
        ('converter_int("abc");', "'abc' nao pode virar Int"),
        ('converter_float("abc");', "'abc' nao pode virar Float"),
        ('de_json("{");', "JSON invalido na linha 1, coluna 2"),
        ("classe P { } P p = P(); para_json(P);", "convertido para JSON"),
        ("Array a = []; a.adicionar(a); para_json(a);", "circular"),
        ("maximo([]);", "vazio"),
        ("maximo(1);", "dois ou mais"),
        ('minimo(1, "a");', "apenas numeros ou apenas textos"),
        ("tamanho(5);", "String, Array ou Object"),
        ('String t = "a"; t.dividir("");', "separador"),
        ('String t = "a"; t.repetir(-1);', "negativa"),
        ('String t = "ab"; t.repetir(500001);', "1000000 caracteres"),
        ('Array a = [1, "x"]; a.ordenar();', "apenas numeros ou apenas textos"),
        ("Array a = []; a.pop();", r"pop\(\) em array vazio"),
        ("Array a = [1]; a.indice(2);", "nao encontrado"),
        ("Array a = [1]; a.mapear(0);", "espera funcao"),
    ],
)
def test_uso_errado_da_erro_claro(codigo, mensagem):
    with pytest.raises(GuruDevError, match=mensagem):
        Interpreter().interpretar(parse(codigo))


def test_ordenar_invalido_nao_altera_a_lista():
    interp = Interpreter()
    interp.interpretar(parse('Array a = [3, 1, "x", 2];'))
    with pytest.raises(GuruDevError):
        interp.interpretar(parse("a.ordenar();"))
    assert interp.env.get("a") == [3, 1, "x", 2]


def test_ler_entrada_sem_dados(monkeypatch):
    def sem_dados():
        raise EOFError

    monkeypatch.setattr("builtins.input", sem_dados)
    with pytest.raises(GuruDevError, match="fim da entrada"):
        Interpreter().interpretar(parse("ler_entrada();"))


# Cada item e uma funcao para que nenhuma chamada herde a lista alterada por outra.
VALORES = [
    lambda: None,
    lambda: True,
    lambda: 0,
    lambda: 3,
    lambda: -8,
    lambda: 2.5,
    lambda: float("inf"),
    lambda: float("nan"),
    lambda: 10**30,
    lambda: "",
    lambda: "b a",
    lambda: [],
    lambda: [3, 1, 2],
    lambda: [1, "x"],
    lambda: {"k": 1},
    lambda: Instancia("P", {}, {}),
]
ALVOS = [(n, f, None) for n, f in NATIVAS.items()]
ALVOS += [
    (f"String.{n}", f, r)
    for n, f in nativas.StringMethods._METHODS.items()
    for r in (lambda: "", lambda: "ab a")
]
ALVOS += [
    (f"Array.{n}", f, r)
    for n, f in nativas.ArrayMethods._METHODS.items()
    for r in (lambda: [], lambda: [3, 1, 2], lambda: [1, "x"])
]
ALVOS += [
    (f"Object.{n}", f, r)
    for n, f in nativas.ObjectMethods._METHODS.items()
    for r in (lambda: {}, lambda: {"k": 1, "x": [1]})
]


@pytest.mark.parametrize("nome, fn, receptor", ALVOS, ids=[a[0] for a in ALVOS])
def test_nenhuma_excecao_do_python_escapa(nome, fn, receptor, monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda: "x")
    for n in range(4):
        for combo in itertools.product(VALORES, repeat=n):
            args = [criar() for criar in combo]
            if receptor:
                args.insert(0, receptor())
            try:
                fn(*args)
            except GuruDevError:
                pass
    capsys.readouterr()
