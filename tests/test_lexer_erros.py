"""Testes de erros lexicos bloqueantes, escapes em strings e nulo/null (PAR-01)."""

import subprocess
import sys
from pathlib import Path

import pytest

from gurudev.interpreter import Interpreter
from gurudev.lexer.gurudev_lexer import build_lexer, tokenize
from gurudev.parser import parse, parse_com_erros

RAIZ = Path(__file__).resolve().parent.parent


def _executar(codigo):
    ast, erros = parse_com_erros(codigo, debug=False)
    assert erros == [], f"Erros inesperados: {erros}"
    assert ast is not None
    interp = Interpreter()
    interp.interpretar(ast)
    return interp


# --- 1. Erros lexicos bloqueantes ---


def test_caractere_ilegal_registra_erro_com_linha_e_coluna_e_bloqueia_parse():
    codigo = "Int x = 10 @;\nescrever(x);"
    lexer = build_lexer()
    lexer.input(codigo)
    while lexer.token():
        pass
    assert len(lexer.errors) == 1
    err = lexer.errors[0]
    assert err["tipo"] == "lexico"
    assert err["estado"] == "INITIAL"
    assert err["linha"] == 1
    assert err["coluna"] == 12
    assert err["caractere"] == "@"

    ast, erros = parse_com_erros(codigo)
    assert ast is None
    assert any(e["tipo"] == "lexico" and e["caractere"] == "@" for e in erros)
    assert parse(codigo) is None


def test_caractere_ilegal_na_cli_retorna_exit_nao_zero_e_nao_executa(tmp_path):
    arq = tmp_path / "ilegal.guru"
    arq.write_text("Int x = 10 @;\nescrever(x);\n", encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-m", "gurudev.cli", "run", str(arq)],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert res.returncode != 0
    assert "10\n" not in res.stdout


def test_caractere_ilegal_em_gurudevcode_e_compensacao_bloqueia_parse():
    cod_bloco = "[bloco]\n¡codigo!\nInt x = 1 @;\n!/codigo!\n[/bloco]"
    ast, erros = parse_com_erros(cod_bloco)
    assert ast is None
    assert any(e["tipo"] == "lexico" and e["estado"] == "GURUDEVCODE" for e in erros)

    cod_comp = (
        "$$bloco$$\n¡codigo!\n!/codigo!\n"
        "$$compensacao$$\n$$erro]\nInt y = 2 @;\n$$/erro$$\n$$/compensacao$$\n"
        "$$/bloco$$"
    )
    ast2, erros2 = parse_com_erros(cod_comp)
    assert ast2 is None
    assert any(e["tipo"] == "lexico" and e["estado"] == "COMPENSACAO" for e in erros2)


def test_erro_sintatico_retornado_em_parse_com_erros():
    ast, erros = parse_com_erros("Int = ;")
    assert ast is None
    assert any(e["tipo"] == "sintatico" for e in erros)


# --- 2. Escapes em strings e strings nao fechadas ---


def test_escapes_em_strings_initial_gurudevcode_e_compensacao():
    interp = _executar(r"""
        String s_nl = "a\nb";
        String s_tab = "a\tb";
        String s_cr = "a\rb";
        String s_quote = "a\"b";
        String s_bs = "a\\b";
        String s_nul = "a\0b";
        Int tam_nl = tamanho(s_nl);
        """)
    assert interp.env.get("s_nl") == "a\nb"
    assert interp.env.get("tam_nl") == 3
    assert interp.env.get("s_tab") == "a\tb"
    assert interp.env.get("s_cr") == "a\rb"
    assert interp.env.get("s_quote") == 'a"b'
    assert interp.env.get("s_bs") == "a\\b"
    assert interp.env.get("s_nul") == "a\0b"

    # Estado gurudevcode
    interp_bloco = _executar(
        "[bloco]\n¡codigo!\n"
        'String b = "x\\ny";\nInt tb = tamanho(b);\n'
        "!/codigo!\n[/bloco]"
    )
    assert interp_bloco.env.get("b") == "x\ny"
    assert interp_bloco.env.get("tb") == 3

    # Estado compensacao
    interp_comp = _executar(
        'String msg = "";\n'
        "$$bloco$$\n¡codigo!\nInt z = 1 / 0;\n!/codigo!\n"
        "$$compensacao$$\n$$erro]\n"
        'msg = "falha\\t\\"ok\\"";\n'
        "$$/erro$$\n$$/compensacao$$\n"
        "$$/bloco$$"
    )
    assert interp_comp.env.get("msg") == 'falha\t"ok"'


@pytest.mark.parametrize(
    "codigo",
    [
        r'String s = "a\qb";',
        r'String s = "a\xb";',
        'String s = "nao fechada;\nescrever(1);',
        '[bloco]\n¡codigo!\nString s = "a\\zb";\n!/codigo!\n[/bloco]',
        '[bloco]\n¡codigo!\nString s = "aberta\n!/codigo!\n[/bloco]',
    ],
)
def test_escape_invalido_ou_string_nao_fechada_bloqueia_parse(codigo):
    ast, erros = parse_com_erros(codigo)
    assert ast is None
    assert any(e["tipo"] == "lexico" for e in erros)


# --- 3. Literal nulo / null ---


def test_literal_nulo_e_null_no_lexer_parser_e_interpretador(capsys):
    toks = tokenize("nulo null")
    assert [(t.type, t.value) for t in toks] == [
        ("NULL_LITERAL", None),
        ("NULL_LITERAL", None),
    ]

    interp = _executar("""
        String s = nulo;
        escrever(s);
        Int x = null;
        Bool eq = s == nulo && x == null && s == null;
        String t = "oi";
        t = nulo;
        """)
    assert capsys.readouterr().out.strip() == "nulo"
    assert interp.env.get("s") is None
    assert interp.env.get("x") is None
    assert interp.env.get("eq") is True
    assert interp.env.get("t") is None

    # Em bloco gurudevcode tambem funciona
    interp2 = _executar(
        "[bloco]\n¡codigo!\nString v = nulo;\nBool ok = v == null;\n!/codigo!\n[/bloco]"
    )
    assert interp2.env.get("v") is None
    assert interp2.env.get("ok") is True
