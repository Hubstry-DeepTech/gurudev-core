"""Testes da CLI (gurudev/cli.py) e do modo interativo (gurudev/repl.py)."""

import importlib.util
import os
import subprocess
import sys

import pytest

from gurudev import __version__, cli
from gurudev.repl import GuruDevRepl

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cli(monkeypatch, *args):
    """Executa a CLI no processo atual e devolve o codigo de saida."""
    monkeypatch.setattr(sys, "argv", ["gurudev", *args])
    try:
        cli.main()
    except SystemExit as saida:
        return saida.code
    return 0


def _repl(*linhas):
    """Digita as linhas num processo real de `gurudev repl`."""
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", "repl"],
        input="\n".join([*linhas, "sair"]) + "\n",
        capture_output=True,
        text=True,
        cwd=RAIZ,
        timeout=60,
    )


# ---------------------------------------------------------------- versao


@pytest.mark.parametrize("comando", ["--version", "-v", "help"])
def test_versao_vem_do_pacote(comando, monkeypatch, capsys):
    assert _cli(monkeypatch, comando) == 0
    saida = capsys.readouterr().out
    assert f"v{__version__}" in saida
    assert "0.1.0-alpha" not in saida


# ---------------------------------------------------------------- run


def test_run_executa_arquivo(tmp_path, monkeypatch, capsys):
    arquivo = tmp_path / "ola.guru"
    arquivo.write_text("Int x = 21 * 2;\nescrever(x);\n", encoding="utf-8")
    assert _cli(monkeypatch, "run", str(arquivo)) == 0
    assert capsys.readouterr().out.strip() == "42"
    assert _cli(monkeypatch, str(arquivo)) == 0
    assert capsys.readouterr().out.strip() == "42"


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("escrever(inexistente);", "erro em runtime"),
        ("Int x = ;", "falha no parsing"),
    ],
)
def test_run_com_programa_invalido_sai_com_1(
    codigo, mensagem, tmp_path, monkeypatch, capsys
):
    arquivo = tmp_path / "erro.guru"
    arquivo.write_text(codigo, encoding="utf-8")
    assert _cli(monkeypatch, "run", str(arquivo)) == 1
    assert mensagem in capsys.readouterr().out


@pytest.mark.parametrize(
    "args, mensagem",
    [
        (["run"], "especifique um arquivo"),
        (["run", "nao_existe.guru"], "nao encontrado"),
        (["run", os.path.join(RAIZ, "pyproject.toml")], "esperado arquivo .guru"),
        (["invalido"], "comando desconhecido"),
    ],
)
def test_uso_incorreto_sai_com_1(args, mensagem, monkeypatch, capsys):
    assert _cli(monkeypatch, *args) == 1
    assert mensagem in capsys.readouterr().out


# ---------------------------------------------------------------- test


@pytest.mark.parametrize("codigo", [0, 1])
def test_comando_test_roda_pytest_no_repositorio(codigo, monkeypatch):
    # subprocess.run e trocado para a suite nao chamar a si mesma
    chamadas = []

    def falso_run(cmd, cwd=None):
        chamadas.append((cmd, cwd))
        return subprocess.CompletedProcess(cmd, codigo)

    monkeypatch.setattr(subprocess, "run", falso_run)
    assert _cli(monkeypatch, "test") == codigo
    assert chamadas == [([sys.executable, "-m", "pytest"], RAIZ)]


def test_comando_test_fora_do_repositorio(tmp_path, monkeypatch, capsys):
    (tmp_path / "tests").mkdir()  # tests/ de outro projeto nao deve rodar
    monkeypatch.setattr(cli, "_repo_dir", str(tmp_path))
    assert _cli(monkeypatch, "test") == 1
    assert "copia do repositorio" in capsys.readouterr().out


def test_comando_test_sem_pytest(monkeypatch, capsys):
    monkeypatch.setattr(importlib.util, "find_spec", lambda nome: None)
    assert _cli(monkeypatch, "test") == 1
    assert "pytest nao encontrado" in capsys.readouterr().out


def test_runner_legado_continua_funcionando():
    r = subprocess.run(
        [sys.executable, "run_interpreter_test.py"],
        capture_output=True,
        text=True,
        cwd=RAIZ,
        timeout=60,
    )
    assert r.returncode == 0, r.stdout + r.stderr


# ---------------------------------------------------------------- repl


def test_repl_guarda_estado_entre_linhas():
    r = _repl("Int a = 10", "Int b = 32", "escrever(a + b)")
    assert r.returncode == 0, r.stderr
    assert f"GuruDev REPL v{__version__}" in r.stdout
    assert "gurudev> 42\n" in r.stdout


def test_repl_aceita_funcao_em_varias_linhas():
    r = _repl(
        "funcao f(Int a) -> Int {",
        "  se (a > 3) {",
        "    return a * 2;",
        "  }",
        "  return 0;",
        "}",
        "escrever(f(4));",
    )
    assert "gurudev> 8\n" in r.stdout
    assert "Erro" not in r.stdout


def test_repl_continua_apos_erro():
    r = _repl("escrever(nada);", "Int x = ;", "Int y = 7;", "escrever(y);")
    assert "GuruDevError: variavel 'nada' nao definida" in r.stdout
    assert "parsing falhou" in r.stdout
    assert "gurudev> 7\n" in r.stdout


def test_repl_limpar_apaga_variaveis():
    r = _repl("Int v = 99;", "limpar", "escrever(v);")
    assert "(interpreter reiniciado)" in r.stdout
    assert "variavel 'v' nao definida" in r.stdout


@pytest.mark.parametrize(
    "codigo, esperado",
    [
        ("se (x > 0) {", True),
        ("Int x = 1 +", True),
        ("funcao f() {\nescrever(1);", True),
        ("funcao f() {\nescrever(1);\n}", False),
        ("Int x = 1;", False),
        ('String s = "{";', False),
        (r'String s = "a\"{";', False),
        ("Int x = 1; // {", False),
        ("Int x = 1; /* ( */", False),
    ],
)
def test_repl_detecta_bloco_aberto(codigo, esperado):
    assert GuruDevRepl()._needs_more(codigo) is esperado
