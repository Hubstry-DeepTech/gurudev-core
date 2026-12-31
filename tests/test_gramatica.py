"""A gramatica nao pode ganhar conflitos novos.

O PLY resolve os conflitos existentes sempre do mesmo jeito; um conflito a
mais pode mudar, em silencio, a leitura de programas que ja funcionam. Os
numeros abaixo sao os da versao 1.1.0 e so podem diminuir.
"""

import io
import logging
import re

import ply.yacc as yacc

from gurudev import parser as parser_mod
from gurudev.parser import parse

SHIFT_REDUCE_MAXIMO = 157
REDUCE_REDUCE_MAXIMO = 43


def _conflitos():
    saida = io.StringIO()
    registro = logging.getLogger("gurudev.teste.gramatica")
    registro.handlers[:] = [logging.StreamHandler(saida)]
    registro.setLevel(logging.DEBUG)
    registro.propagate = False
    try:
        yacc.yacc(
            module=parser_mod,
            start="programa",
            debug=True,
            write_tables=False,
            debugfile=None,
            errorlog=registro,
            debuglog=registro,
        )
    finally:
        registro.handlers[:] = []
    texto = saida.getvalue()
    achados = {}
    for tipo in ("shift/reduce", "reduce/reduce"):
        achado = re.search(rf"(\d+) {tipo} conflicts?", texto)
        achados[tipo] = int(achado.group(1)) if achado else 0
    return achados


def test_a_gramatica_nao_ganhou_conflitos():
    conflitos = _conflitos()
    assert conflitos["shift/reduce"] <= SHIFT_REDUCE_MAXIMO, conflitos
    assert conflitos["reduce/reduce"] <= REDUCE_REDUCE_MAXIMO, conflitos


def test_medir_os_conflitos_nao_troca_o_parser_em_uso(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    antes = parser_mod._get_cached_parser()
    _conflitos()
    assert parser_mod._get_cached_parser() is antes
    assert parse("Int x = 1; x += 1;") is not None
    assert list(tmp_path.iterdir()) == []  # nada de parsetab.py nem parser.out
