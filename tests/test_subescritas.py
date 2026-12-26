"""Testes de [subescritas], opt-in allow_foreign_exec e compensacao real (LING-05)."""

import subprocess
import sys
from pathlib import Path

import pytest

from gurudev.interpreter import GuruDevError, Interpreter
from gurudev.parser import parse

RAIZ = Path(__file__).resolve().parent.parent


def _executar(codigo, allow_foreign_exec=False):
    ast = parse(codigo, debug=False)
    assert ast is not None, f"Falha de parse em:\n{codigo}"
    interp = Interpreter(allow_foreign_exec=allow_foreign_exec)
    interp.interpretar(ast)
    return interp


BLOCO_PYTHON = """
[bloco]
¡codigo!
    Int base = 10;
!/codigo!
[subescritas]
¿python?
        resultado_py = 20 + 22
        print("PY_EXECUTADO")
?/python?
[/subescritas]
[/bloco]
"""


def test_default_seguro_nao_executa_subescrita_python_a1(capsys):
    interp = _executar(BLOCO_PYTHON)
    assert capsys.readouterr().out == ""
    assert interp.env.get("base") == 10
    assert not interp.env.has("resultado_py")
    assert interp.last_subscrita_result == {
        "__lang__": "python",
        "__executado__": False,
        "__skipped__": "allow_foreign_exec=False",
    }
    # Analise estatica via Alexandria continua ativa mesmo sem executar exec()
    assert len(interp.subscrita_analyses) == 1
    assert interp.subscrita_analyses[0].language_comparison is not None


def test_opt_in_executa_subescrita_python_indentada_e_expoe_variaveis(capsys):
    interp = _executar(BLOCO_PYTHON, allow_foreign_exec=True)
    assert "PY_EXECUTADO" in capsys.readouterr().out
    assert interp.env.get("resultado_py") == 42
    assert interp.last_subscrita_result["resultado_py"] == 42
    assert len(interp.subscrita_analyses) == 1


def test_erro_em_subescrita_python_dispara_compensacao_erro():
    codigo = """
    String estado = "inicial";
    $$bloco$$
    ¡codigo!
        estado = "codigo";
    !/codigo!
    $$subescritas$$
    ¿python?
    1 / 0
    ?/python?
    $$/subescritas$$
    $$compensacao$$
    $$erro]
        estado = "compensado_erro";
    $$/erro$$
    $$/compensacao$$
    $$/bloco$$
    """
    interp = _executar(codigo, allow_foreign_exec=True)
    assert interp.env.get("estado") == "compensado_erro"
    assert interp.last_subscrita_result["__executado__"] is False
    assert "division by zero" in interp.last_subscrita_result["__error__"]


def test_erro_em_subescrita_python_dispara_compensacao_alternativa():
    codigo = """
    String estado = "inicial";
    $$bloco$$
    ¡codigo!
    !/codigo!
    $$subescritas$$
    ¿python?
    raise ValueError("falha simulada")
    ?/python?
    $$/subescritas$$
    $$compensacao$$
    $$alternativa]
        estado = "compensado_alt";
    $$/alternativa$$
    $$/compensacao$$
    $$/bloco$$
    """
    interp = _executar(codigo, allow_foreign_exec=True)
    assert interp.env.get("estado") == "compensado_alt"
    assert "falha simulada" in interp.last_subscrita_result["__error__"]


def test_erro_em_subescrita_python_sem_compensacao_propaga_gurudev_error():
    codigo = """
    [bloco]
    ¡codigo!
    !/codigo!
    [subescritas]
    ¿python?
    1 / 0
    ?/python?
    [/subescritas]
    [/bloco]
    """
    with pytest.raises(GuruDevError, match="erro em subescrita python"):
        _executar(codigo, allow_foreign_exec=True)


@pytest.mark.parametrize(
    "tag,conteudo",
    [
        ("rust", "fn main() {}"),
        ("javascript", "console.log(1);"),
        ("sql", "SELECT 1;"),
    ],
)
def test_linguagens_sem_runtime_registram_nao_executado(tag, conteudo):
    codigo = f"""
    [bloco]
    ¡codigo!
    !/codigo!
    [subescritas]
    ¿{tag}?
    {conteudo}
    ?/{tag}?
    [/subescritas]
    [/bloco]
    """
    interp = _executar(codigo, allow_foreign_exec=True)
    assert interp.last_subscrita_result == {
        "__lang__": tag,
        "__executado__": False,
    }
    assert len(interp.subscrita_analyses) == 1


def test_paralelo_executa_sequencialmente_provisorio_b1(capsys):
    codigo = """
    paralelo {
        escrever("A");
        escrever("B");
    }
    """
    _executar(codigo)
    assert capsys.readouterr().out.splitlines() == ["A", "B"]


def test_cli_flag_allow_python_subescrita_controla_execucao():
    exemplo = RAIZ / "examples" / "quantum_demo.guru"

    r_padrao = subprocess.run(
        [sys.executable, "-m", "gurudev.cli", "run", str(exemplo)],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert r_padrao.returncode == 0, r_padrao.stdout + r_padrao.stderr
    assert "Subescrita Python executada com sucesso" not in r_padrao.stdout

    r_optin = subprocess.run(
        [
            sys.executable,
            "-m",
            "gurudev.cli",
            "run",
            "--allow-python-subescrita",
            str(exemplo),
        ],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert r_optin.returncode == 0, r_optin.stdout + r_optin.stderr
    assert "Subescrita Python executada com sucesso" in r_optin.stdout
    assert "Soma Python: 30" in r_optin.stdout
