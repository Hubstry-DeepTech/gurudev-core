"""
Testes gerados a partir do fuzzing (fuzz/). Ver fuzz/README.md.

- test_regressao: cada caso mínimo de falha deve terminar sem exceção Python
  vazando (status OK, SINTAXE ou ERRO_GURU). Casos com causa documentada em
  fuzz/analise-falhas.md entram como xfail(strict=True): quando o bug for
  corrigido, o teste passa a "XPASS" e falha, avisando para tirar o xfail.
- test_conformidade: programas do corpus devem manter a mesma saída (ou o mesmo
  erro da linguagem, quando o caso traz a chave "erro").

Os programas rodam no executor isolado (processo próprio, timeout, limite de
memória), então um caso que trava ou estoura memória não derruba o pytest. Onde
não há fork (Windows), rodam em fuzz/executor_portatil.py, com o mesmo resultado.
"""

import json
import os
import sys

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
DADOS = os.path.join(AQUI, "fuzz_regressoes")
sys.path.insert(0, os.path.join(REPO, "fuzz"))

STATUS_ACEITOS = {"OK", "SINTAXE", "ERRO_GURU"}


def _carregar(nome):
    caminho = os.path.join(DADOS, nome)
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def _ler(arquivo):
    with open(os.path.join(DADOS, arquivo), encoding="utf-8") as f:
        return f.read()


CASOS = _carregar("casos.json")
CONFORMIDADE = _carregar("conformidade.json")


@pytest.fixture(scope="module")
def executor():
    if not hasattr(os, "fork"):
        from executor_portatil import ExecutorPortatil

        yield ExecutorPortatil(REPO)
        return
    from executor import Executor

    with Executor(REPO, timeout=5) as ex:
        yield ex


@pytest.mark.parametrize("caso", CASOS, ids=[c["arquivo"] for c in CASOS])
def test_regressao(caso, executor, request):
    if caso.get("xfail"):
        marca = pytest.mark.xfail(strict=True, reason=caso["xfail"])
        request.applymarker(marca)
    r = executor.rodar(_ler(caso["arquivo"]))
    detalhe = f"{r.get('status')} {r.get('exc', '')} em {r.get('local', '?')}"
    assert r["status"] in STATUS_ACEITOS, detalhe


@pytest.mark.parametrize("caso", CONFORMIDADE, ids=[c["arquivo"] for c in CONFORMIDADE])
def test_conformidade(caso, executor):
    r = executor.rodar(_ler(caso["arquivo"]))
    # "erro": programa que a linguagem passou a recusar, com a mensagem esperada
    esperado = "ERRO_GURU" if "erro" in caso else "OK"
    assert r["status"] == esperado, f"{r.get('status')} {r.get('exc', '')}"
    assert r.get("msg") == caso.get("erro")
    assert r["saida"] == caso["saida"]


@pytest.mark.skipif(not hasattr(os, "fork"), reason="compara com o executor de fork")
def test_executor_portatil_da_o_mesmo_resultado(executor):
    from executor_portatil import ExecutorPortatil

    portatil = ExecutorPortatil(REPO)
    for caso in (CASOS + CONFORMIDADE)[::12]:
        codigo = _ler(caso["arquivo"])
        a, b = executor.rodar(codigo), portatil.rodar(codigo)
        for campo in ("status", "exc", "msg", "saida"):
            assert a.get(campo) == b.get(campo), (caso["arquivo"], campo)


def test_executor_fuzz_limites_por_plataforma():
    import executor as fuzz_executor

    class _ResourceFalso:
        RLIM_INFINITY = -1
        RLIMIT_AS = 1
        RLIMIT_CPU = 2
        RLIMIT_FSIZE = 3
        RLIMIT_NPROC = 4

        def __init__(self, falhar_em=()):
            self.falhar_em = set(falhar_em)
            self.aplicados = {}

        def getrlimit(self, _rec):
            return (-1, -1)

        def setrlimit(self, rec, lim):
            if rec in self.falhar_em:
                raise ValueError("not allowed")
            self.aplicados[rec] = lim

    cfg = {"memoria_mb": 256, "timeout": 5.0}

    res_linux = _ResourceFalso()
    out_linux = fuzz_executor._aplicar_limites_filho(
        cfg, mod_resource=res_linux, plataforma="linux"
    )
    assert out_linux == {
        "RLIMIT_AS": True,
        "RLIMIT_CPU": True,
        "RLIMIT_FSIZE": True,
        "RLIMIT_NPROC": True,
    }
    assert res_linux.aplicados[res_linux.RLIMIT_AS] == (
        256 * 1024 * 1024,
        256 * 1024 * 1024,
    )

    res_mac = _ResourceFalso(
        falhar_em={_ResourceFalso.RLIMIT_AS, _ResourceFalso.RLIMIT_NPROC}
    )
    out_mac = fuzz_executor._aplicar_limites_filho(
        cfg, mod_resource=res_mac, plataforma="darwin"
    )
    assert "RLIMIT_AS" not in out_mac
    assert res_mac.RLIMIT_AS not in res_mac.aplicados
    assert out_mac["RLIMIT_CPU"] is True
    assert out_mac["RLIMIT_FSIZE"] is True
    assert out_mac["RLIMIT_NPROC"] is False
