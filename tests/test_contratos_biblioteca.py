"""Contratos executaveis da Biblioteca Padrao (runtime atual).

Cada caso corresponde a uma linha "funciona" ou "use hoje" da secao
"Estado de implementacao" de docs/BIBLIOTECA_PADRAO.md. Se o runtime
deixar de cumprir um contrato, a documentacao precisa ser revista.

Itens documentados e nao implementados (Math, Texto, NOM, VOC.ler)
ficam fora deste teste positivo.
"""

import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

# (id, codigo GuruDev, entrada padrao, saida esperada)
CONTRATOS = [
    (
        "VOC.escrever",
        'VOC.escrever("ok");\nVOC.escrever("ok");',
        "",
        "ok\nok\n",
    ),
    (
        "VOC.imprimir",
        'VOC.imprimir("ok");\nVOC.imprimir("ok");',
        "",
        "ok\nok\n",
    ),
    (
        "ler_entrada",
        "String n = ler_entrada();\nescrever(n);",
        "Ana\n",
        "Ana\n",
    ),
    ("absoluto", "escrever(absoluto(-5));", "", "5\n"),
    ("raiz", "escrever(raiz(16));", "", "4\n"),
    ("arredondar", "escrever(arredondar(3.7));", "", "4\n"),
    ("teto", "escrever(teto(2.1));", "", "3\n"),
    ("piso", "escrever(piso(2.9));", "", "2\n"),
    ("div_inteira", "escrever(div_inteira(-7, 3));", "", "-3\n"),
    ("formatar_numero", "escrever(formatar_numero(2.675, 2));", "", "2.67\n"),
    (
        "eh_numero",
        'escrever(eh_numero("2.50"), eh_numero("2,50"));',
        "",
        "verdadeiro falso\n",
    ),
    (
        "ler_entrada_toda",
        "String t = ler_entrada_toda();\nescrever(tamanho(t));",
        "Ana\nBia\n",
        "8\n",
    ),
    (
        "escrever_erro",
        'escrever_erro("aviso");\nescrever("ok");',
        "",
        "ok\n",
    ),
    ("tamanho", 'escrever(tamanho("abc"));', "", "3\n"),
    (
        "String.maiusculo",
        'String t = "abc";\nescrever(t.maiusculo());',
        "",
        "ABC\n",
    ),
    (
        "String.minusculo",
        'String t = "ABC";\nescrever(t.minusculo());',
        "",
        "abc\n",
    ),
]


@pytest.mark.parametrize(
    "codigo,entrada,esperado",
    [c[1:] for c in CONTRATOS],
    ids=[c[0] for c in CONTRATOS],
)
def test_contrato_executa(codigo, entrada, esperado, tmp_path):
    arquivo = tmp_path / "contrato.guru"
    arquivo.write_text(codigo + "\n", "utf-8")
    r = subprocess.run(
        [sys.executable, "-m", "gurudev.cli", "run", str(arquivo)],
        cwd=RAIZ,
        input=entrada,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout == esperado
