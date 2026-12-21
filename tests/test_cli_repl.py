"""Testes unitarios da CLI (src/cli.py) e do REPL (src/repl.py)."""

import builtins
import importlib.util
import subprocess
import sys
from unittest.mock import MagicMock

import pytest

from src import __version__
from src import cli
from src.repl import GuruDevRepl


class TestCli:
    def test_version_matches_package_version(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "argv", ["gurudev", "--version"])
        cli.main()
        out = capsys.readouterr().out
        assert f"GuruDev v{__version__}" in out
        assert "0.1.0-alpha" not in out

    def test_help_displays_version_and_commands(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "argv", ["gurudev", "help"])
        cli.main()
        out = capsys.readouterr().out
        assert f"v{__version__}" in out
        assert "gurudev run" in out
        assert "gurudev repl" in out
        assert "gurudev test" in out

    def test_unknown_command_exits_with_code_1(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "argv", ["gurudev", "comando_invalido"])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 1
        assert "comando desconhecido" in capsys.readouterr().out

    def test_run_missing_argument_exits_with_code_1(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "argv", ["gurudev", "run"])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 1
        assert "especifique um arquivo .guru" in capsys.readouterr().out

    def test_run_nonexistent_file_exits_with_code_1(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "argv", ["gurudev", "run", "nao_existe_xyz.guru"])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 1
        assert "nao encontrado" in capsys.readouterr().out

    def test_run_wrong_extension_exits_with_code_1(self, tmp_path, monkeypatch, capsys):
        arquivo = tmp_path / "script.txt"
        arquivo.write_text('escrever("oi");\n', encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["gurudev", "run", str(arquivo)])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 1
        assert "esperado arquivo .guru" in capsys.readouterr().out

    def test_run_valid_guru_file(self, tmp_path, monkeypatch, capsys):
        arquivo = tmp_path / "ola.guru"
        arquivo.write_text("Int x = 21 * 2;\nescrever(x);\n", encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["gurudev", "run", str(arquivo)])
        cli.main()
        assert capsys.readouterr().out.strip() == "42"

    def test_run_direct_guru_path_shortcut(self, tmp_path, monkeypatch, capsys):
        arquivo = tmp_path / "direto.guru"
        arquivo.write_text('escrever("ok");\n', encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["gurudev", str(arquivo)])
        cli.main()
        assert capsys.readouterr().out.strip() == "ok"

    def test_run_runtime_error_exits_with_code_1(self, tmp_path, monkeypatch, capsys):
        arquivo = tmp_path / "erro.guru"
        arquivo.write_text("escrever(variavel_inexistente);\n", encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["gurudev", "run", str(arquivo)])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 1
        assert "erro em runtime" in capsys.readouterr().out

    def test_command_test_invokes_pytest(self, monkeypatch):
        fake_result = MagicMock(returncode=0)
        chamadas = []

        def fake_run(cmd):
            chamadas.append(cmd)
            return fake_result

        monkeypatch.setattr(subprocess, "run", fake_run)
        monkeypatch.setattr(sys, "argv", ["gurudev", "test"])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 0
        assert len(chamadas) == 1
        assert chamadas[0][:3] == [sys.executable, "-m", "pytest"]

    def test_command_test_without_pytest_exits_with_code_1(self, monkeypatch, capsys):
        monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)
        monkeypatch.setattr(sys, "argv", ["gurudev", "test"])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 1
        assert "pytest nao encontrado" in capsys.readouterr().out


class TestRepl:
    def test_repl_exec_persists_state_between_lines(self, capsys):
        repl = GuruDevRepl()
        repl._exec("Int a = 10")
        repl._exec("Int b = 32")
        repl._exec("escrever(a + b)")
        assert capsys.readouterr().out.strip() == "42"

    def test_repl_recovers_after_runtime_and_syntax_errors(self, capsys):
        repl = GuruDevRepl()
        repl._exec("escrever(nao_existe)")
        err_out = capsys.readouterr().out
        assert "GuruDevError" in err_out

        repl._exec("Int x = 7")
        repl._exec("escrever(x)")
        assert capsys.readouterr().out.strip() == "7"

    def test_repl_interactive_loop_limpar_and_sair(self, monkeypatch, capsys):
        entradas = iter(
            [
                "Int v = 99;",
                "escrever(v);",
                "limpar",
                "escrever(v);",
                "sair",
            ]
        )
        monkeypatch.setattr(builtins, "input", lambda _prompt="": next(entradas))
        repl = GuruDevRepl()
        repl.run()
        out = capsys.readouterr().out
        assert f"GuruDev REPL v{__version__}" in out
        assert "99" in out
        assert "(interpreter reiniciado)" in out
        assert "GuruDevError" in out

    def test_repl_needs_more_detection(self):
        repl = GuruDevRepl()
        assert repl._needs_more("if (x > 0) {") is True
        assert repl._needs_more("Int x = 1 +") is True
        assert repl._needs_more("Int x = 1;") is False
