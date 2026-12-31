"""Funcoes da biblioteca acrescentadas na 1.2.0.

div_inteira, escrever_erro, ler_entrada_toda, formatar_numero e eh_numero.

Cada programa roda no interpretador e na maquina virtual (compilar, gravar em
.gurub, carregar e executar), e os dois tem de dar a mesma saida, a mesma
saida de erro e o mesmo erro. `tentar`/`capturar` so existe no interpretador.
"""

import contextlib
import io
import itertools
import os
import random
import subprocess
import sys

import pytest

from gurudev import GVM, GuruDevError, nativas
from gurudev.compilador import compilar
from gurudev.gurub import desserializar, serializar
from gurudev.interpreter import Interpreter
from gurudev.parser import parse

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOVAS = ("div_inteira", "escrever_erro", "ler_entrada_toda", "formatar_numero")
NOVAS += ("eh_numero",)


def _rodar(codigo, motor, entrada="", preparar=None):
    """(saida, saida de erro, (mensagem, linha) ou None)."""
    arvore = parse(codigo)
    assert arvore is not None, codigo
    saida, erros = io.StringIO(), io.StringIO()
    antiga = sys.stdin
    sys.stdin = io.StringIO(entrada)
    falha = None
    try:
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erros):
            try:
                if motor == "gvm":
                    programa = desserializar(serializar(compilar(arvore, "p.guru")))
                    GVM().executar(programa)
                else:
                    interp = Interpreter()
                    interp.definir_arquivo_principal("p.guru")
                    if preparar:
                        preparar(interp)
                    interp.interpretar(arvore)
            except GuruDevError as erro:
                falha = (str(erro), erro.linha)
    finally:
        sys.stdin = antiga
    return saida.getvalue(), erros.getvalue(), falha


def _nos_dois(codigo, entrada=""):
    """Resultado do interpretador, depois de conferir que a GVM deu o mesmo."""
    gabarito = _rodar(codigo, "interpretador", entrada)
    assert _rodar(codigo, "gvm", entrada) == gabarito, codigo
    return gabarito


def _saida(codigo, entrada=""):
    saida, erros, falha = _nos_dois(codigo, entrada)
    assert falha is None, falha
    assert erros == ""
    return saida


def _erro(codigo, entrada=""):
    falha = _nos_dois(codigo, entrada)[2]
    assert falha is not None, codigo
    return falha


def test_as_cinco_funcoes_estao_registradas():
    registro = nativas.Builtins.registro()
    for nome in NOVAS:
        assert callable(registro[nome]), nome


# ---------------------------------------------------------------- div_inteira


@pytest.mark.parametrize(
    "a, b, esperado",
    [
        (7, 2, 3),
        (-7, 3, -3),
        (7, -3, -3),
        (-7, -3, 2),
        (6, 3, 2),
        (-6, 3, -2),
        (0, 5, 0),
        (0, -5, 0),
        (1, 2, 0),
        (-1, 2, -1),
        (1, -2, -1),
        (5, 1, 5),
        (5, -1, -5),
        (5, 7, 0),
        (-5, 7, -1),
        (90071992547409930, 10, 9007199254740993),
        (-90071992547409930, 10, -9007199254740993),
        (10**40 + 6, 7, (10**40 + 6) // 7),
        (-(10**40), 3, -(10**40) // 3),
        (2**63, -1, -(2**63)),
        (123456789012345678901234567890, 987654321, 124999998873437499901),
    ],
)
def test_div_inteira_arredonda_para_baixo_e_e_exata(a, b, esperado):
    assert _saida(f"escrever(div_inteira({a}, {b}));") == f"{esperado}\n"
    # mesma regra do Python: quociente * divisor + resto volta ao dividendo
    assert esperado == a // b and esperado * b + a % b == a


def test_div_inteira_nao_passa_por_decimal():
    """piso(a / b) erra acima de 2**53; div_inteira nao."""
    programa = (
        "Int a = 90071992547409930;\n"
        "escrever(div_inteira(a, 10));\n"
        "escrever(piso(a / 10));\n"
    )
    assert _saida(programa) == "9007199254740993\n9007199254740992\n"


def test_div_inteira_devolve_int_e_fecha_com_o_resto():
    programa = (
        "para (Int a : [-7, -1, 0, 1, 7, 100]) {\n"
        "    para (Int b : [-3, -1, 1, 2, 9]) {\n"
        "        Int q = div_inteira(a, b);\n"
        '        se (tipo_de(q) != "Int") { escrever("tipo errado"); }\n'
        '        se (q * b + a % b != a) { escrever("conta errada", a, b); }\n'
        "    }\n"
        "}\n"
        'escrever("conferido");\n'
    )
    assert _saida(programa) == "conferido\n"


@pytest.mark.parametrize(
    "chamada, mensagem",
    [
        ("div_inteira(1, 0)", "div_inteira(): divisao por zero"),
        ("div_inteira(0, 0)", "div_inteira(): divisao por zero"),
        (
            "div_inteira(7.0, 2)",
            "div_inteira() espera Int no argumento 1, recebeu Float",
        ),
        (
            "div_inteira(7, 2.0)",
            "div_inteira() espera Int no argumento 2, recebeu Float",
        ),
        (
            "div_inteira(7, 0.0)",
            "div_inteira() espera Int no argumento 2, recebeu Float",
        ),
        (
            "div_inteira(verdadeiro, 2)",
            "div_inteira() espera Int no argumento 1, recebeu Bool",
        ),
        (
            "div_inteira(7, falso)",
            "div_inteira() espera Int no argumento 2, recebeu Bool",
        ),
        (
            'div_inteira("7", 2)',
            "div_inteira() espera Int no argumento 1, recebeu String",
        ),
        (
            "div_inteira(nulo, 2)",
            "div_inteira() espera Int no argumento 1, recebeu Void",
        ),
        (
            "div_inteira([7], 2)",
            "div_inteira() espera Int no argumento 1, recebeu Array",
        ),
        ("div_inteira(7)", "div_inteira() espera 2 argumento(s), recebeu 1"),
        ("div_inteira(7, 2, 1)", "div_inteira() espera 2 argumento(s), recebeu 3"),
        ("div_inteira()", "div_inteira() espera 2 argumento(s), recebeu 0"),
    ],
)
def test_div_inteira_recusa_o_que_nao_e_inteiro_e_a_divisao_por_zero(chamada, mensagem):
    assert _erro(f'escrever("antes");\nescrever({chamada});') == (mensagem, 2)


# ---------------------------------------------------------------- escrever_erro

VALORES_DE_ESCRITA = [
    '"texto"',
    '"a", 1, verdadeiro',
    "nulo",
    "falso",
    "42",
    "-7",
    "2.0",
    "2.5",
    "1 / 3",
    '[1, "a", [2.0, nulo]]',
    '{"a": 1, "b": [verdadeiro]}',
    '"ação — 日本"',
    '"duas\\nlinhas"',
    '""',
    "",
    "piso",
    "potencia(10, 2)",
]


@pytest.mark.parametrize("valores", VALORES_DE_ESCRITA)
def test_escrever_erro_formata_como_escrever_e_usa_a_saida_de_erro(valores):
    na_saida = _nos_dois(f"escrever({valores});")
    no_erro = _nos_dois(f"escrever_erro({valores});")
    assert na_saida[2] is None and no_erro[2] is None
    assert na_saida[1] == "" and no_erro[0] == ""
    assert no_erro[1] == na_saida[0] and no_erro[1].endswith("\n")


def test_escrever_erro_nao_mistura_as_duas_saidas_e_devolve_nulo():
    programa = (
        'escrever("um");\n'
        'escrever_erro("aviso", 2);\n'
        'escrever("tres");\n'
        'escrever(escrever_erro("fim"));\n'
    )
    assert _nos_dois(programa) == ("um\ntres\nnulo\n", "aviso 2\nfim\n", None)


def test_escrever_erro_com_numero_grande_demais_e_erro_da_linguagem():
    programa = (
        'String d = "9";\n'
        "Int n = converter_int(d.repetir(4000));\n"
        "escrever_erro(n * n);\n"
    )
    assert _erro(programa) == ("numero grande demais para exibir", 3)


def test_escrever_erro_sem_saida_de_erro_nao_escreve_em_outro_lugar(
    monkeypatch, capsys
):
    monkeypatch.setattr(sys, "stderr", None)
    Interpreter().interpretar(parse('escrever_erro("perdido"); escrever("ok");'))
    monkeypatch.undo()
    lido = capsys.readouterr()
    assert (lido.out, lido.err) == ("ok\n", "")


def test_escrever_erro_caractere_que_a_saida_nao_aceita_e_erro_da_linguagem(
    monkeypatch,
):
    estreita = io.TextIOWrapper(io.BytesIO(), encoding="ascii", errors="strict")
    monkeypatch.setattr(sys, "stderr", estreita)
    with pytest.raises(GuruDevError, match="nao aceita um caractere"):
        Interpreter().interpretar(parse('escrever_erro("ação");'))


# ---------------------------------------------------------------- ler_entrada_toda


@pytest.mark.parametrize(
    "entrada",
    [
        "",
        "uma linha\n",
        "sem quebra no fim",
        "a\nb\n\nc\n",
        "ação — 日本\n",
        "a\r\nb\rc\n",
        "\n",
        "x" * 5000,
    ],
)
def test_ler_entrada_toda_devolve_tudo_e_depois_texto_vazio(entrada):
    programa = (
        "String tudo = ler_entrada_toda();\n"
        "escrever(tamanho(tudo));\n"
        "escrever_erro(tudo);\n"
        "String resto = ler_entrada_toda();\n"
        'escrever(tamanho(resto), tipo_de(resto), resto == "");\n'
    )
    saida, erros, falha = _nos_dois(programa, entrada)
    assert falha is None
    assert saida == f"{len(entrada)}\n0 String verdadeiro\n"
    assert erros == entrada + "\n"


def test_ler_entrada_toda_continua_de_onde_ler_entrada_parou():
    programa = (
        "String primeira = ler_entrada();\n"
        "String resto = ler_entrada_toda();\n"
        'escrever(primeira + "|" + resto + "|");\n'
    )
    assert _saida(programa, "um\ndois\ntres\n") == "um|dois\ntres\n|\n"


def test_depois_de_ler_entrada_toda_ler_entrada_acusa_o_fim():
    programa = "ler_entrada_toda();\nler_entrada();\n"
    assert _erro(programa, "a\nb\n") == ("ler_entrada(): fim da entrada", 2)


def test_ler_entrada_toda_nao_aceita_argumento():
    assert _erro("ler_entrada_toda(1);") == (
        "ler_entrada_toda() espera 0 argumento(s), recebeu 1",
        1,
    )


def test_ler_entrada_toda_le_em_pedacos(monkeypatch):
    monkeypatch.setattr(nativas, "_BLOCO_ENTRADA", 7)
    entrada = "".join(f"linha {n}\n" for n in range(40))
    programa = "escrever(tamanho(ler_entrada_toda()));"
    assert _saida(programa, entrada) == f"{len(entrada)}\n"


@pytest.mark.parametrize(
    "entrada, cabe",
    [("a" * 64, True), ("a" * 65, False), ("é" * 32, True), ("é" * 33, False)],
)
def test_ler_entrada_toda_tem_limite_em_bytes(entrada, cabe, monkeypatch):
    monkeypatch.setattr(nativas, "MAX_BYTES_ENTRADA", 64)
    monkeypatch.setattr(nativas, "_BLOCO_ENTRADA", 16)
    programa = "escrever(tamanho(ler_entrada_toda()));"
    saida, _, falha = _nos_dois(programa, entrada)
    if cabe:
        assert (saida, falha) == (f"{len(entrada)}\n", None)
    else:
        assert falha == ("ler_entrada_toda(): a entrada passa de 64 bytes", 1)


def test_limite_de_ler_entrada_toda_e_de_64_mib():
    assert nativas.MAX_BYTES_ENTRADA == 64 * 1024 * 1024


def test_ler_entrada_toda_sem_entrada_padrao_devolve_texto_vazio(monkeypatch):
    interp = Interpreter()
    monkeypatch.setattr(sys, "stdin", None)
    interp.interpretar(parse("String t = ler_entrada_toda();"))
    assert interp.env.get("t") == ""


class _EntradaQueFalha:
    def __init__(self, falha):
        self.falha = falha

    def read(self, quantidade=-1):
        raise self.falha


@pytest.mark.parametrize(
    "falha, mensagem",
    [
        (OSError("leitura recusada"), "nao foi possivel ler a entrada"),
        (ValueError("I/O operation on closed file"), "nao foi possivel ler"),
        (
            UnicodeDecodeError("utf-8", b"\xff", 0, 1, "byte invalido"),
            "nao esta na codificacao esperada",
        ),
    ],
)
def test_falha_de_leitura_da_entrada_e_erro_da_linguagem(falha, mensagem, monkeypatch):
    monkeypatch.setattr(sys, "stdin", _EntradaQueFalha(falha))
    with pytest.raises(GuruDevError, match=mensagem):
        Interpreter().interpretar(parse("ler_entrada_toda();"))


class _TextoComDefeito(str):
    def encode(self, *args, **kwargs):
        raise ValueError("defeito simulado")


class _EntradaDeTextoComDefeito:
    def read(self, quantidade=-1):
        return _TextoComDefeito("abc")


def test_defeito_depois_da_leitura_nao_vira_falha_de_leitura(monkeypatch):
    monkeypatch.setattr(sys, "stdin", _EntradaDeTextoComDefeito())
    programa = (
        "tentar { ler_entrada_toda(); }\n"
        'capturar (erro) { escrever("capturou", erro.mensagem); }\n'
    )
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        with pytest.raises(ValueError, match="defeito simulado") as falha:
            Interpreter().interpretar(parse(programa))
    assert not isinstance(falha.value, GuruDevError)
    assert saida.getvalue() == ""


# ---------------------------------------------------------------- formatar_numero


@pytest.mark.parametrize(
    "chamada, esperado",
    [
        ("formatar_numero(2.675, 2)", "2.67"),  # o Float guardado e 2.67499999...
        ("formatar_numero(1.005, 2)", "1.00"),
        ("formatar_numero(0.125, 2)", "0.12"),  # empate exato: vai para o par
        ("formatar_numero(0.375, 2)", "0.38"),
        ("formatar_numero(2.5, 0)", "2"),
        ("formatar_numero(3.5, 0)", "4"),
        ("formatar_numero(12.5, 2)", "12.50"),
        ("formatar_numero(3.14159, 3)", "3.142"),
        ("formatar_numero(-3.14159, 1)", "-3.1"),
        ("formatar_numero(-0.001, 2)", "-0.00"),
        ("formatar_numero(0.0, 1)", "0.0"),
        ("formatar_numero(1 / 3, 20)", "0.33333333333333331483"),
        ("formatar_numero(1234567.891, 0)", "1234568"),
        ("formatar_numero(5, 0)", "5"),
        ("formatar_numero(5, 2)", "5.00"),
        ("formatar_numero(-5, 3)", "-5.000"),
        ("formatar_numero(0, 1)", "0.0"),
        ("formatar_numero(90071992547409930, 1)", "90071992547409930.0"),
        ("formatar_numero(10 * 10 * 10, 20)", "1000." + "0" * 20),
        ('formatar_numero(converter_float("inf"), 2)', "inf"),
        ('formatar_numero(converter_float("-inf"), 2)', "-inf"),
        ('formatar_numero(converter_float("nan"), 2)', "nan"),
        ("tipo_de(formatar_numero(1, 0))", "String"),
    ],
)
def test_formatar_numero(chamada, esperado):
    assert _saida(f"escrever({chamada});") == esperado + "\n"


def test_formatar_numero_segue_o_formato_de_casas_fixas_do_python():
    sorteio = random.Random(120)
    valores = [sorteio.uniform(-1000, 1000) for _ in range(60)]
    valores += [n / 1000 for n in range(0, 2000, 37)]  # inclui empates de 3 casas
    linhas, esperado = [], []
    for posicao, valor in enumerate(valores):
        casas = posicao % 21
        linhas.append(f"escrever(formatar_numero({valor!r}, {casas}));")
        esperado.append(format(valor, f".{casas}f"))
    assert _saida("\n".join(linhas)).splitlines() == esperado


def test_formatar_numero_escreve_inteiro_exato_sem_passar_por_decimal():
    grande = 3**200
    assert _saida(f"escrever(formatar_numero({grande}, 2));") == f"{grande}.00\n"
    assert format(grande, ".2f") != f"{grande}.00"  # pelo Float, perderia algarismos


@pytest.mark.parametrize(
    "chamada, mensagem",
    [
        ("formatar_numero(1.5, 21)", "as casas devem ficar entre 0 e 20"),
        ("formatar_numero(1.5, -1)", "as casas devem ficar entre 0 e 20"),
        ("formatar_numero(1, 21)", "as casas devem ficar entre 0 e 20"),
        ("formatar_numero(1.5, 2.0)", "espera Int no argumento 2, recebeu Float"),
        ("formatar_numero(1.5, verdadeiro)", "espera Int no argumento 2, recebeu Bool"),
        ('formatar_numero(1.5, "2")', "espera Int no argumento 2, recebeu String"),
        ('formatar_numero("1.5", 2)', "espera numero no argumento 1, recebeu String"),
        (
            "formatar_numero(verdadeiro, 2)",
            "espera numero no argumento 1, recebeu Bool",
        ),
        ("formatar_numero(nulo, 2)", "espera numero no argumento 1, recebeu Void"),
        ("formatar_numero(1.5)", "espera 2 argumento(s), recebeu 1"),
        ("formatar_numero(1.5, 2, 3)", "espera 2 argumento(s), recebeu 3"),
    ],
)
def test_formatar_numero_recusa_casas_e_tipos_invalidos(chamada, mensagem):
    texto, linha = _erro(f"escrever({chamada});")
    assert texto.startswith("formatar_numero()") and mensagem in texto
    assert linha == 1


def test_formatar_numero_de_inteiro_grande_demais_para_exibir():
    programa = (
        'String d = "9";\n'
        "Int n = converter_int(d.repetir(4000));\n"
        "escrever(formatar_numero(n * n, 2));\n"
    )
    assert _erro(programa) == ("numero grande demais para exibir", 3)


# ---------------------------------------------------------------- eh_numero

ACEITOS = ["0", "7", "007", "12", "-3", "+4", "2.50", "-0.5", "+10.25", "0.0"]
ACEITOS += ["9" * 400, "1." + "0" * 400, "-" + "1" * 30 + ".5"]
RECUSADOS = ["", " ", "1 ", " 1", "1 2", "\t1", "1\n", "\n1", "1,5", "1.5,0"]
RECUSADOS += ["1e3", "1E3", "1e-3", "2.5e10", ".5", "5.", ".", "-", "+", "--1"]
RECUSADOS += ["+-1", "1-", "1.2.3", "1..2", "inf", "-inf", "nan", "Infinity"]
RECUSADOS += ["1_000", "0x10", "١٢", "１２", "½", "abc", "1a", "a1", "- 1", "1.-5"]
RECUSADOS += ["verdadeiro", "nulo", "1/2", "$5", "5%", "1.5f", "+.5", "-5."]


def _literal(texto):
    escapes = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t", "\r": "\\r"}
    return '"' + "".join(escapes.get(c, c) for c in texto) + '"'


@pytest.mark.parametrize("texto", ACEITOS)
def test_eh_numero_aceita(texto):
    assert _saida(f"escrever(eh_numero({_literal(texto)}));") == "verdadeiro\n"


@pytest.mark.parametrize("texto", RECUSADOS)
def test_eh_numero_recusa(texto):
    assert _saida(f"escrever(eh_numero({_literal(texto)}));") == "falso\n"


def test_tudo_o_que_eh_numero_aceita_converter_float_aceita():
    """Conferido pela propria linguagem, texto a texto, nos dois motores."""
    alfabeto = "0123456789+-. ,e_"
    sorteio = random.Random(2026)
    textos = set(ACEITOS + RECUSADOS)
    textos.update("".join(par) for par in itertools.product("05+-.,e ", repeat=2))
    textos.update("".join(trio) for trio in itertools.product("5+-.", repeat=3))
    while len(textos) < 2500:
        tamanho = sorteio.randint(1, 7)
        textos.add("".join(sorteio.choice(alfabeto) for _ in range(tamanho)))
    lista = "[" + ", ".join(_literal(t) for t in sorted(textos)) + "]"
    programa = (
        f"Array textos = {lista};\n"
        "Int aceitos = 0;\n"
        "para (String t : textos) {\n"
        "    se (eh_numero(t)) {\n"
        "        Float f = converter_float(t);\n"
        "        aceitos += 1;\n"
        "    }\n"
        "}\n"
        "escrever(aceitos);\n"
    )
    aceitos = int(_saida(programa))
    assert aceitos == sum(1 for t in textos if nativas.Builtins.eh_numero(t))
    assert 150 < aceitos < len(textos) - 1500


def test_eh_numero_e_mais_restrita_que_converter_float():
    """converter_float aceita formas que eh_numero recusa de proposito."""
    for texto in (" 1 ", "1e3", "inf", ".5", "5.", "1_000", "١٢"):
        programa = (
            f"escrever(eh_numero({_literal(texto)}));\n"
            f"escrever(tipo_de(converter_float({_literal(texto)})));\n"
        )
        assert _saida(programa) == "falso\nFloat\n", texto


@pytest.mark.parametrize(
    "chamada, mensagem",
    [
        ("eh_numero(5)", "eh_numero() espera String no argumento 1, recebeu Int"),
        ("eh_numero(2.5)", "eh_numero() espera String no argumento 1, recebeu Float"),
        ("eh_numero(nulo)", "eh_numero() espera String no argumento 1, recebeu Void"),
        (
            'eh_numero(["1"])',
            "eh_numero() espera String no argumento 1, recebeu Array",
        ),
        ("eh_numero()", "eh_numero() espera 1 argumento(s), recebeu 0"),
        ('eh_numero("1", "2")', "eh_numero() espera 1 argumento(s), recebeu 2"),
    ],
)
def test_eh_numero_so_recebe_texto(chamada, mensagem):
    assert _erro(f"escrever({chamada});") == (mensagem, 1)


# ---------------------------------------------------------------- nomes do programa


@pytest.mark.parametrize(
    "programa, saida",
    [
        (
            "funcao div_inteira(Int a, Int b) -> Int { retorna a + b; }\n"
            "escrever(div_inteira(7, 2));\n",
            "9\n",
        ),
        (
            'funcao escrever_erro(String a) { escrever("meu " + a); }\n'
            'escrever_erro("aviso");\n',
            "meu aviso\n",
        ),
        (
            'funcao ler_entrada_toda() -> String { retorna "fixo"; }\n'
            "escrever(ler_entrada_toda());\n",
            "fixo\n",
        ),
        (
            'funcao formatar_numero(Int n) -> String { retorna "<" + n + ">"; }\n'
            "escrever(formatar_numero(5));\n",
            "<5>\n",
        ),
        (
            "funcao eh_numero(Int n) -> Bool { retorna n > 0; }\n"
            "escrever(eh_numero(5), eh_numero(-5));\n",
            "verdadeiro falso\n",
        ),
        (
            "Int div_inteira = 3;\n"
            'String escrever_erro = "a";\n'
            "Array ler_entrada_toda = [1];\n"
            "Float formatar_numero = 2.5;\n"
            "Bool eh_numero = falso;\n"
            "div_inteira += 1;\n"
            "escrever(div_inteira, escrever_erro, ler_entrada_toda);\n"
            "escrever(formatar_numero, eh_numero);\n",
            "4 a [1]\n2.5 falso\n",
        ),
        (
            "funcao f(Int div_inteira, String eh_numero) -> String {\n"
            "    retorna eh_numero + div_inteira;\n"
            "}\n"
            'escrever(f(1, "a"));\n',
            "a1\n",
        ),
        (
            'Object o = {"eh_numero": 1, "formatar_numero": 2};\n'
            "o.eh_numero += 10;\n"
            "escrever(o.eh_numero, o.formatar_numero);\n",
            "11 2\n",
        ),
        (
            "para (Int div_inteira : [1, 2]) { escrever(div_inteira); }\n",
            "1\n2\n",
        ),
    ],
)
def test_funcao_ou_variavel_do_programa_com_o_mesmo_nome_continua_valendo(
    programa, saida
):
    assert _saida(programa) == saida


def test_variavel_com_o_nome_nao_esconde_a_funcao_como_nas_outras_nativas():
    programa = (
        "Int piso = 1;\n"
        "Int div_inteira = 1;\n"
        "escrever(piso(2.5), div_inteira(7, 2), piso + div_inteira);\n"
    )
    assert _saida(programa) == "2 3 2\n"


def test_as_funcoes_valem_como_valor():
    programa = (
        "Funcao f = div_inteira;\n"
        "escrever(f(9, 2), tipo_de(eh_numero));\n"
        'Array textos = ["1.5", "x", "-2"];\n'
        "escrever(textos.mapear(eh_numero));\n"
        "escrever(textos.filtrar(eh_numero));\n"
    )
    assert _saida(programa) == (
        "4 Funcao\n[verdadeiro, falso, verdadeiro]\n['1.5', '-2']\n"
    )


def test_classe_pode_ter_metodo_com_o_nome():
    programa = (
        "classe Conta {\n"
        '    funcao eh_numero(String t) -> String { retorna "metodo " + t; }\n'
        "    funcao div_inteira() -> Int { retorna div_inteira(9, 2); }\n"
        "}\n"
        "Conta c = Conta();\n"
        'escrever(c.eh_numero("x"), c.div_inteira());\n'
    )
    saida = _rodar(programa, "interpretador")
    assert saida == ("metodo x 4\n", "", None)


# ---------------------------------------------------------------- tentar/capturar

CAPTURAVEIS = [
    ("div_inteira(1, 0);", "div_inteira(): divisao por zero"),
    ("div_inteira(1.5, 2);", "div_inteira() espera Int no argumento 1, recebeu Float"),
    ("div_inteira(1);", "div_inteira() espera 2 argumento(s), recebeu 1"),
    (
        "formatar_numero(1.5, 21);",
        "formatar_numero(): as casas devem ficar entre 0 e 20",
    ),
    (
        'formatar_numero("a", 2);',
        "formatar_numero() espera numero no argumento 1, recebeu String",
    ),
    ("eh_numero(5);", "eh_numero() espera String no argumento 1, recebeu Int"),
    ("ler_entrada_toda(1);", "ler_entrada_toda() espera 0 argumento(s), recebeu 1"),
    (
        'String d = "9"; Int n = converter_int(d.repetir(4000)); escrever_erro(n * n);',
        "numero grande demais para exibir",
    ),
]


@pytest.mark.parametrize("oracao, mensagem", CAPTURAVEIS)
def test_erros_das_funcoes_sao_capturaveis(oracao, mensagem):
    programa = (
        "tentar {\n"
        f"    {oracao}\n"
        '    escrever("nao chega aqui");\n'
        "} capturar (erro) {\n"
        "    escrever(erro.mensagem);\n"
        "    escrever(erro.linha);\n"
        "}\n"
        'escrever("segue");\n'
    )
    saida, erros, falha = _rodar(programa, "interpretador")
    assert falha is None and erros == ""
    assert saida == f"{mensagem}\n2\nsegue\n"


def test_limite_e_falha_de_leitura_da_entrada_sao_capturaveis(monkeypatch):
    programa = (
        "tentar { ler_entrada_toda(); } capturar (erro) { escrever(erro.mensagem); }"
    )
    monkeypatch.setattr(nativas, "MAX_BYTES_ENTRADA", 4)
    saida = _rodar(programa, "interpretador", "cinco")[0]
    assert saida == "ler_entrada_toda(): a entrada passa de 4 bytes\n"
    monkeypatch.setattr(sys, "stdin", _EntradaQueFalha(OSError("recusada")))
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        Interpreter().interpretar(parse(programa))
    assert saida.getvalue() == "ler_entrada_toda(): nao foi possivel ler a entrada\n"


class _InteiroComDefeito(int):
    def __floordiv__(self, outro):
        raise TypeError("defeito simulado")


class _FluxoComDefeito:
    def write(self, texto):
        raise TypeError("defeito simulado")

    def read(self, quantidade=-1):
        raise TypeError("defeito simulado")

    def flush(self):
        pass


class _PadraoComDefeito:
    def fullmatch(self, texto):
        raise ValueError("defeito simulado")


def _com_inteiro_defeituoso(interp):
    interp.env.decl("x", _InteiroComDefeito(8))


def _defeito_em(nome, monkeypatch):
    """Prepara um defeito interno na nativa; devolve (oracao, preparar)."""
    if nome == "div_inteira":
        return "div_inteira(x, 2);", _com_inteiro_defeituoso
    if nome == "escrever_erro":
        monkeypatch.setattr(sys, "stderr", _FluxoComDefeito())
        return 'escrever_erro("a");', None
    if nome == "ler_entrada_toda":
        monkeypatch.setattr(sys, "stdin", _FluxoComDefeito())
        return "ler_entrada_toda();", None
    if nome == "formatar_numero":
        monkeypatch.setattr(nativas, "MAX_CASAS", None)
        return "formatar_numero(1.5, 2);", None
    monkeypatch.setattr(nativas, "_TEXTO_NUMERICO", _PadraoComDefeito())
    return 'eh_numero("1");', None


@pytest.mark.parametrize("nome", NOVAS)
def test_defeito_interno_nas_funcoes_nao_e_capturado(nome, monkeypatch):
    """Excecao do Python dentro da nativa nao vira erro da linguagem."""
    oracao, preparar = _defeito_em(nome, monkeypatch)
    programa = (
        "tentar {\n"
        f"    {oracao}\n"
        "} capturar (erro) {\n"
        '    escrever("capturou o que nao devia");\n'
        "}\n"
    )
    arvore = parse(programa)
    interp = Interpreter()
    if preparar:
        preparar(interp)
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        with pytest.raises((TypeError, ValueError)) as falha:
            interp.interpretar(arvore)
    assert not isinstance(falha.value, GuruDevError)
    assert "defeito simulado" in str(falha.value) or nome == "formatar_numero"
    assert saida.getvalue() == ""


def test_estouro_de_pilha_em_escrever_erro_nao_e_capturado():
    programa = (
        "Array a = [];\n"
        "Array b = a;\n"
        "para (Int i = 0; i < 100000; i += 1) { b = [b]; }\n"
        'tentar { escrever_erro(b); } capturar (erro) { escrever("capturou"); }\n'
    )
    saida, _, falha = _rodar(programa, "interpretador")
    assert saida == ""
    assert falha == ("escrever_erro(): estrutura circular ou profunda demais", 4)


# ---------------------------------------------------------------- linha de comando


def _cli(*args, entrada=None, cwd=None):
    """Roda o gurudev em modo de texto, para valer tambem no Windows."""
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", *args],
        cwd=cwd or RAIZ,
        input=entrada,
        stdin=subprocess.DEVNULL if entrada is None else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
    )


PROGRAMA_DE_FILTRO = (
    "String texto = ler_entrada_toda();\n"
    "Int soma = 0;\n"
    "Int ruins = 0;\n"
    'para (String linha : texto.dividir("\\n")) {\n'
    "    se (linha.vazio()) { continua; }\n"
    "    se (eh_numero(linha)) {\n"
    "        soma += converter_int(converter_float(linha) * 100);\n"
    "    } senao {\n"
    '        escrever_erro("ignorado: " + linha);\n'
    "        ruins += 1;\n"
    "    }\n"
    "}\n"
    'escrever("total", formatar_numero(soma / 100, 2));\n'
    'escrever("media inteira", div_inteira(soma, 300));\n'
    "se (ruins > 0) { sair(3); }\n"
)


def test_cli_separa_saida_e_saida_de_erro_e_le_a_entrada_ate_o_fim(tmp_path):
    programa = tmp_path / "filtro.guru"
    programa.write_text(PROGRAMA_DE_FILTRO, encoding="utf-8")
    r = _cli("run", str(programa), entrada="1.50\nação\n2\n1,5\n-0.25\n")
    assert r.stdout == "total 3.25\nmedia inteira 1\n"
    assert r.stderr == "ignorado: ação\nignorado: 1,5\n"
    assert r.returncode == 3


def test_cli_na_maquina_virtual_da_o_mesmo_resultado(tmp_path):
    programa = tmp_path / "filtro.guru"
    programa.write_text(PROGRAMA_DE_FILTRO, encoding="utf-8")
    entrada = "10\nx\n0.5\n"
    direto = _cli("run", str(programa), entrada=entrada)
    compilado = _cli("compilar", str(programa))
    assert compilado.returncode == 0, compilado.stdout
    na_gvm = _cli("executar", str(tmp_path / "filtro.gurub"), entrada=entrada)
    assert direto.stdout == na_gvm.stdout == "total 10.50\nmedia inteira 3\n"
    assert direto.stderr == na_gvm.stderr == "ignorado: x\n"
    assert direto.returncode == na_gvm.returncode == 3


@pytest.mark.parametrize("motor", ["run", "executar"])
def test_cli_mantem_a_ordem_quando_as_duas_saidas_vao_para_o_mesmo_lugar(
    motor, tmp_path
):
    programa = tmp_path / "ordem.guru"
    programa.write_text(
        'escrever("a");\nescrever_erro("b");\nescrever("c");\nescrever_erro("d");\n',
        encoding="utf-8",
    )
    if motor == "executar":
        assert _cli("compilar", str(programa)).returncode == 0
        programa = tmp_path / "ordem.gurub"
    # sem PYTHONUNBUFFERED, que esconderia a falta do esvaziamento
    ambiente = {k: v for k, v in os.environ.items() if k != "PYTHONUNBUFFERED"}
    r = subprocess.run(
        [sys.executable, "-m", "gurudev.cli", motor, str(programa)],
        cwd=RAIZ,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**ambiente, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
    )
    assert (r.returncode, r.stdout) == (0, "a\nb\nc\nd\n")


def test_cli_sem_entrada_ler_entrada_toda_devolve_vazio_e_nao_espera(tmp_path):
    programa = tmp_path / "vazio.guru"
    programa.write_text(
        'String t = ler_entrada_toda();\nescrever("lido", tamanho(t));\n',
        encoding="utf-8",
    )
    r = _cli("run", str(programa))
    assert (r.returncode, r.stdout, r.stderr) == (0, "lido 0\n", "")
    r = _cli("run", str(programa), entrada="")
    assert (r.returncode, r.stdout) == (0, "lido 0\n")


def test_cli_entrega_a_entrada_inteira_em_utf8(tmp_path):
    programa = tmp_path / "eco.guru"
    programa.write_text(
        "String t = ler_entrada_toda();\n"
        'escrever_arquivo("copia.txt", t);\n'
        "escrever(tamanho(t));\n",
        encoding="utf-8",
    )
    texto = "linha um\nação — 日本\nsem quebra no fim"
    r = _cli("run", str(programa), entrada=texto, cwd=str(tmp_path))
    assert (r.returncode, r.stdout) == (0, f"{len(texto)}\n")
    assert (tmp_path / "copia.txt").read_bytes() == texto.encode("utf-8")


def _cli_em_bytes(motor, programa, entrada, modo):
    """Roda com bytes reais na entrada; modo e a variavel que a configura."""
    if motor == "executar":
        assert _cli("compilar", str(programa)).returncode == 0
        programa = programa.with_suffix(".gurub")
    ambiente = {
        k: v
        for k, v in os.environ.items()
        if k not in ("PYTHONIOENCODING", "PYTHONUTF8")
    }
    r = subprocess.run(
        [sys.executable, "-m", "gurudev.cli", motor, str(programa)],
        cwd=RAIZ,
        input=entrada,
        capture_output=True,
        timeout=120,
        env={**ambiente, "PYTHONPATH": RAIZ, **modo},
    )
    return r.returncode, r.stdout.decode("utf-8").replace("\r\n", "\n")


MODOS_DA_ENTRADA = [
    {"PYTHONUTF8": "1"},  # surrogateescape, como o padrao no Linux
    {"PYTHONIOENCODING": "utf-8:surrogateescape"},
    {"PYTHONIOENCODING": "utf-8:strict"},
]


@pytest.mark.parametrize("motor", ["run", "executar"])
@pytest.mark.parametrize("modo", MODOS_DA_ENTRADA)
@pytest.mark.parametrize(
    "entrada",
    [b"\xff", b"abc\xffdef", "ação".encode("latin-1"), b"fim cortado \xc3"],
)
def test_cli_recusa_entrada_invalida_em_utf8(entrada, modo, motor, tmp_path):
    programa = tmp_path / "bytes.guru"
    programa.write_text(
        "String t = ler_entrada_toda();\nescrever(tamanho(t));\n", encoding="utf-8"
    )
    codigo, saida = _cli_em_bytes(motor, programa, entrada, modo)
    assert codigo == 1
    assert "ler_entrada_toda(): a entrada nao esta na codificacao esperada" in saida
    assert "linha 1" in saida


@pytest.mark.parametrize("modo", MODOS_DA_ENTRADA)
def test_cli_entrada_invalida_e_erro_capturavel(modo, tmp_path):
    programa = tmp_path / "bytes.guru"
    programa.write_text(
        "tentar { ler_entrada_toda(); }\n"
        'capturar (erro) { escrever("capturou:", erro.mensagem); }\n',
        encoding="utf-8",
    )
    assert _cli_em_bytes("run", programa, b"a\xffb", modo) == (
        0,
        "capturou: ler_entrada_toda(): a entrada nao esta na codificacao esperada\n",
    )


@pytest.mark.parametrize("motor", ["run", "executar"])
@pytest.mark.parametrize("modo", MODOS_DA_ENTRADA)
def test_cli_entrada_valida_em_bytes_depois_de_ler_entrada(modo, motor, tmp_path):
    programa = tmp_path / "bytes.guru"
    programa.write_text(
        "String a = ler_entrada();\n"
        "String t = ler_entrada_toda();\n"
        "escrever(tamanho(a), tamanho(t));\n",
        encoding="utf-8",
    )
    entrada = "ação\n日本 😀 fim".encode("utf-8")
    assert _cli_em_bytes(motor, programa, entrada, modo) == (0, "4 8\n")


def test_cli_erro_de_div_inteira_traz_arquivo_e_linha(tmp_path):
    programa = tmp_path / "zero.guru"
    programa.write_text("Int a = 5;\nescrever(div_inteira(a, 0));\n", encoding="utf-8")
    r = _cli("run", str(programa))
    assert r.returncode == 1
    assert "GuruDevError: div_inteira(): divisao por zero" in r.stdout
    assert f"  em {programa}, linha 2" in r.stdout
