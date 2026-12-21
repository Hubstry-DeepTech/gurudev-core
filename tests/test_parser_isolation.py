"""Testes de isolamento das tabelas LALR do PLY (EMP-03)."""

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from gurudev import parser as parser_mod
from gurudev.interpreter import Interpreter
from gurudev.parser import parse

RAIZ = Path(__file__).resolve().parent.parent


def test_parse_usa_cache_singleton_em_memoria():
    p1 = parser_mod._get_cached_parser()
    p2 = parser_mod._get_cached_parser()
    assert p1 is p2


def test_parse_nao_vaza_estado_entre_chamadas_e_apos_erro_sintatico():
    ast1 = parse("Int x = 10;\nInt y = 20;")
    assert ast1 is not None
    assert ast1.elementos[0].valor.lineno == 1
    assert ast1.elementos[1].valor.lineno == 2

    # Erro sintatico no meio nao deve corromper o parser cacheado
    ast_erro = parse("Int = ;")
    assert ast_erro is None

    ast2 = parse("Int z = 42;")
    assert ast2 is not None
    assert ast2.elementos[0].valor.lineno == 1
    interp = Interpreter().interpretar(ast2)
    assert interp.env.get("z") == 42


def test_build_parser_nao_cria_parsetab_nem_parser_out_no_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = parser_mod.build_parser(debug=False)
    assert p is not None
    assert not (tmp_path / "parsetab.py").exists()
    assert not (tmp_path / "parser.out").exists()
    assert not (RAIZ / "gurudev" / "parsetab.py").exists()
    assert not (RAIZ / "gurudev" / "parser.out").exists()


@pytest.mark.skipif(os.name != "posix", reason="permissao chmod 0o555 e POSIX")
def test_gurudev_run_em_diretorio_somente_leitura(tmp_path):
    ro_dir = tmp_path / "somente_leitura"
    ro_dir.mkdir()
    exemplo = RAIZ / "examples" / "hello.guru"
    ro_dir.chmod(stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP)
    try:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(RAIZ) + (
            os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
        )
        res = subprocess.run(
            [sys.executable, "-m", "gurudev.cli", "run", str(exemplo)],
            cwd=ro_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert res.returncode == 0, res.stdout + res.stderr
        assert "Ola, GuruDev!" in res.stdout
        assert not (ro_dir / "parsetab.py").exists()
        assert not (ro_dir / "parser.out").exists()
        assert not (RAIZ / "gurudev" / "parsetab.py").exists()
        assert not (RAIZ / "gurudev" / "parser.out").exists()
    finally:
        ro_dir.chmod(stat.S_IRWXU)
