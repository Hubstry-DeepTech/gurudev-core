"""Programas salvos no Windows: linhas terminadas em CRLF e marca BOM."""

import subprocess
import sys

import pytest

LIB = "funcao dobro(Int x) -> Int {\n    return x * 2;\n}\n"
PRINCIPAL = (
    'importar "lib.guru" como lib;\n'
    "// comentario\n"
    "/* comentario\n   em duas linhas */\n"
    "se (verdadeiro) {\n    escrever(lib.dobro(21));\n}\n"
)
SIMPLES = (
    '[bloco]\n[sobrescrita]\n[ont="acao"]\n[/sobrescrita]\n'
    "¡codigo!\nescrever(42);\n!/codigo!\n[/bloco]\n"
)


def _cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _gravar(caminho, texto, bom):
    dados = texto.replace("\n", "\r\n").encode("utf-8")
    caminho.write_bytes((b"\xef\xbb\xbf" if bom else b"") + dados)
    return caminho


@pytest.mark.parametrize("bom", [False, True])
def test_run_e_check_com_modulo_importado(tmp_path, bom):
    _gravar(tmp_path / "lib.guru", LIB, bom)
    principal = _gravar(tmp_path / "p.guru", PRINCIPAL, bom)
    r = _cli("run", principal)
    assert (r.returncode, r.stdout) == (0, "42\n"), r.stdout + r.stderr
    assert _cli("check", principal).returncode == 0


@pytest.mark.parametrize("bom", [False, True])
def test_matriz_compilar_e_executar(tmp_path, bom):
    programa = _gravar(tmp_path / "s.guru", SIMPLES, bom)
    assert _cli("matriz", programa).returncode == 0
    r = _cli("compilar", programa)
    assert r.returncode == 0, r.stdout + r.stderr
    r = _cli("executar", tmp_path / "s.gurub")
    assert (r.returncode, r.stdout) == (0, "42\n"), r.stdout + r.stderr


def test_linha_do_erro_nao_muda(tmp_path):
    programa = _gravar(tmp_path / "e.guru", "Int x = 1;\n\nescrever(y);\n", False)
    r = _cli("run", programa)
    assert r.returncode == 1 and "linha 3" in r.stdout
