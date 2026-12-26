"""Prova de uso geral: cinco programas em GuruDev rodando pela linha de comando.

Os resultados esperados sao calculados aqui em Python, por outro caminho
(modulos csv e json, sorted), e comparados com o que os programas produzem.
"""

import csv
import io
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from gurudev.verificacao import verificar_arquivo

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "examples" / "uso_geral"
DADOS = PASTA / "dados"
PROGRAMAS = [
    "contar.guru",
    "csv_vendas.guru",
    "json_pedidos.guru",
    "algoritmos.guru",
    "estoque/principal.guru",
]


def _rodar(programa, *args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", "run", str(PASTA / programa), *args],
        cwd=cwd or PASTA,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "PYTHONPATH": str(RAIZ), "PYTHONIOENCODING": "utf-8"},
    )


def _escrever(caminho, texto):
    caminho.write_bytes(texto.encode("utf-8"))
    return caminho


@pytest.mark.parametrize("programa", PROGRAMAS)
def test_programa_passa_no_check(programa):
    resultado = verificar_arquivo(str(PASTA / programa))
    assert resultado.ok, [p.texto() for p in resultado.problemas]


def test_projeto_tem_tres_arquivos_ou_mais():
    resultado = verificar_arquivo(str(PASTA / "estoque" / "principal.guru"))
    assert len(resultado.arquivos) == 4


# ---------------------------------------------------------------- contar


def test_contar_um_arquivo():
    r = _rodar("contar.guru", "dados/poema.txt")
    texto = (DADOS / "poema.txt").read_text(encoding="utf-8")
    esperado = f"{texto.count(chr(10))} {len(texto.split())} {len(texto)}"
    assert (r.returncode, r.stdout) == (0, f"{esperado} dados/poema.txt\n")


def test_contar_varios_arquivos_com_total_e_mais_frequentes():
    r = _rodar("contar.guru", "--top", "2", "dados/poema.txt", "dados/curto.txt")
    assert r.returncode == 0, r.stdout
    linhas = r.stdout.splitlines()
    assert linhas[0] == "2 16 72 dados/poema.txt"
    assert linhas[1] == "3 4 18 dados/curto.txt"  # acentos contam como 1 caractere
    assert linhas[2] == "5 20 90 total"
    assert linhas[3:] == ["2 a", "2 de"]


def test_contar_grava_em_arquivo(tmp_path):
    entrada = _escrever(tmp_path / "t.txt", "um dois\ndois três\nTRÊS três\n")
    saida = tmp_path / "saida.txt"
    r = _rodar("contar.guru", "--saida", str(saida), "--top", "5", str(entrada))
    assert (r.returncode, r.stdout) == (0, "")
    assert saida.read_text(encoding="utf-8").splitlines() == [
        f"3 6 28 {entrada}",
        "3 três",
        "2 dois",
        "1 um",
    ]


def test_contar_arquivo_vazio(tmp_path):
    vazio = _escrever(tmp_path / "vazio.txt", "")
    r = _rodar("contar.guru", str(vazio))
    assert (r.returncode, r.stdout) == (0, f"0 0 0 {vazio}\n")


@pytest.mark.parametrize(
    "args, codigo, mensagem",
    [
        ([], 2, "uso: contar.guru"),
        (["--top"], 2, "uso: contar.guru"),
        (["--top", "x", "dados/poema.txt"], 2, "uso: contar.guru"),
        (["--top", "3"], 2, "uso: contar.guru"),
        (["nao_existe.txt"], 1, "arquivo nao encontrado: nao_existe.txt"),
    ],
)
def test_contar_erros(args, codigo, mensagem):
    r = _rodar("contar.guru", *args)
    assert r.returncode == codigo
    assert mensagem in r.stdout


# ---------------------------------------------------------------- CSV


def _totais_em_python(texto, coluna):
    unidades, valores = Counter(), Counter()
    for linha in csv.DictReader(io.StringIO(texto)):
        if not any(linha.values()):
            continue
        unidades[linha[coluna]] += int(linha["quantidade"])
        valores[linha[coluna]] += int(linha["quantidade"]) * float(linha["preco"])
    return [
        [chave, str(unidades[chave]), f"{valores[chave]:.2f}"]
        for chave in sorted(unidades)
    ]


@pytest.mark.parametrize("coluna", ["vendedor", "produto", "data"])
def test_csv_agrupa_como_o_modulo_csv_do_python(coluna, tmp_path):
    saida = tmp_path / "totais.csv"
    r = _rodar("csv_vendas.guru", "dados/vendas.csv", str(saida), coluna)
    assert r.returncode == 0, r.stdout
    assert r.stdout == "6 vendas, 3 grupos, total 338.40\n"
    texto = (DADOS / "vendas.csv").read_text(encoding="utf-8")
    lidas = list(csv.reader(io.StringIO(saida.read_text(encoding="utf-8"))))
    assert lidas[0] == [coluna, "unidades", "total"]
    assert lidas[1:] == _totais_em_python(texto, coluna)


def test_csv_coluna_padrao_aspas_e_fim_de_linha_do_windows(tmp_path):
    entrada = _escrever(
        tmp_path / "v.csv",
        "data,vendedor,produto,quantidade,preco\r\n"
        '2026-01-01,"Sá, ""Zé""",Lápis,2,0.05\r\n'
        '2026-01-02,"Sá, ""Zé""",Lápis,1,1\r\n',
    )
    saida = tmp_path / "t.csv"
    r = _rodar("csv_vendas.guru", str(entrada), str(saida))
    assert r.returncode == 0, r.stdout
    assert saida.read_bytes().decode("utf-8") == (
        'vendedor,unidades,total\n"Sá, ""Zé""",3,1.10\n'
    )


@pytest.mark.parametrize(
    "conteudo, mensagem",
    [
        ("a,b,c\n1,2,3\n", "cabecalho inesperado"),
        (
            "{cab}\n2026-01-01,Ana,Caneta,dois,1.0\n",
            "linha 2: quantidade invalida: dois",
        ),
        (
            "{cab}\n2026-01-01,Ana,Caneta,2,1.0\nx,y,z,1,1,5\n",
            "linha 3: esperados 5 campos",
        ),
        ("{cab}\n2026-01-01,Ana,Caneta,2,-1.0\n", "linha 2: preco invalido: -1.0"),
        ("{cab}\n2026-01-01,Ana,Caneta,2,1.2.3\n", "linha 2: preco invalido"),
    ],
)
def test_csv_dados_invalidos_nao_geram_saida(conteudo, mensagem, tmp_path):
    cabecalho = "data,vendedor,produto,quantidade,preco"
    entrada = _escrever(tmp_path / "ruim.csv", conteudo.replace("{cab}", cabecalho))
    saida = tmp_path / "t.csv"
    r = _rodar("csv_vendas.guru", str(entrada), str(saida))
    assert r.returncode == 1
    assert mensagem in r.stdout
    assert not saida.exists()


@pytest.mark.parametrize(
    "args, codigo, mensagem",
    [
        ([], 2, "uso: csv_vendas.guru"),
        (["so_um.csv"], 2, "uso: csv_vendas.guru"),
        (["a", "b", "c", "d"], 2, "uso: csv_vendas.guru"),
        (["nao_existe.csv", "s.csv"], 1, "arquivo nao encontrado"),
        (["dados/vendas.csv", "s.csv", "preco"], 1, "coluna de agrupamento invalida"),
        (["dados/vendas.csv", "s.csv", "cor"], 1, "coluna de agrupamento invalida"),
    ],
)
def test_csv_uso_incorreto(args, codigo, mensagem, tmp_path):
    r = _rodar("csv_vendas.guru", *args)
    assert r.returncode == codigo
    assert mensagem in r.stdout
    assert not (PASTA / "s.csv").exists()


# ---------------------------------------------------------------- JSON


def _resumo_em_python(pedidos):
    validos, clientes, cancelados = [], {}, 0
    for pedido in pedidos:
        if pedido["status"] == "cancelado":
            cancelados += 1
            continue
        total = round(sum(i["qtd"] * i["preco"] for i in pedido["itens"]), 2)
        validos.append(
            {
                "id": pedido["id"],
                "cliente": pedido["cliente"],
                "itens": len(pedido["itens"]),
                "total": total,
            }
        )
        resumo = clientes.setdefault(pedido["cliente"], {"pedidos": 0, "total": 0.0})
        resumo["pedidos"] += 1
        resumo["total"] = round(resumo["total"] + total, 2)
    return {
        "pedidos": validos,
        "por_cliente": {nome: clientes[nome] for nome in sorted(clientes)},
        "cancelados": cancelados,
    }


def test_json_transforma_como_o_modulo_json_do_python(tmp_path):
    saida = tmp_path / "resumo.json"
    r = _rodar("json_pedidos.guru", "dados/pedidos.json", str(saida))
    assert (r.returncode, r.stdout) == (0, "3 pedidos validos, 1 cancelados\n")
    entrada = json.loads((DADOS / "pedidos.json").read_text(encoding="utf-8"))
    obtido = json.loads(saida.read_text(encoding="utf-8"))
    assert obtido == _resumo_em_python(entrada)
    assert list(obtido["por_cliente"]) == ["Ana", "Carla"]


def test_json_lista_vazia_e_texto_acentuado(tmp_path):
    entrada = _escrever(tmp_path / "e.json", "[]")
    saida = tmp_path / "s.json"
    r = _rodar("json_pedidos.guru", str(entrada), str(saida))
    assert r.returncode == 0, r.stdout
    assert json.loads(saida.read_text(encoding="utf-8")) == {
        "pedidos": [],
        "por_cliente": {},
        "cancelados": 0,
    }
    pedido = {"id": 7, "cliente": "João Ávila", "status": "pago", "itens": []}
    _escrever(entrada, json.dumps([pedido], ensure_ascii=False))
    r = _rodar("json_pedidos.guru", str(entrada), str(saida))
    assert r.returncode == 0, r.stdout
    assert "João Ávila" in saida.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "conteudo, mensagem",
    [
        ('{"a": 1}', "a raiz do JSON deve ser uma lista"),
        ("[1]", "pedido 1: nao e objeto"),
        ('[{"id": 1}]', "pedido 1: falta a chave 'cliente'"),
        (
            '[{"id": "1", "cliente": "A", "status": "pago", "itens": []}]',
            "pedido 1: 'id' deveria ser Int, e String",
        ),
        (
            '[{"id": 1, "cliente": "A", "status": "pago", '
            '"itens": [{"produto": "x"}]}]',
            "pedido 1: falta a chave 'qtd'",
        ),
        (
            '[{"id": 1, "cliente": "A", "status": "pago", '
            '"itens": [{"produto": "x", "qtd": 1, "preco": "caro"}]}]',
            "'preco' deveria ser Numero, e String",
        ),
        ("[{]", "de_json(): JSON invalido na linha 1"),
    ],
)
def test_json_dados_invalidos(conteudo, mensagem, tmp_path):
    entrada = _escrever(tmp_path / "ruim.json", conteudo)
    saida = tmp_path / "s.json"
    r = _rodar("json_pedidos.guru", str(entrada), str(saida))
    assert r.returncode == 1
    assert mensagem in r.stdout
    assert not saida.exists()


def test_json_uso_incorreto():
    r = _rodar("json_pedidos.guru")
    assert r.returncode == 2 and "uso: json_pedidos.guru" in r.stdout
    r = _rodar("json_pedidos.guru", "nao_existe.json", "s.json")
    assert r.returncode == 1 and "arquivo nao encontrado" in r.stdout


# ---------------------------------------------------------------- classes


ESTOQUE = [
    "C01 Caderno x50 = R$ 625,00",
    "I01 Iogurte x10 (vence em 0 dias) = R$ 0,00",
    "L01 Leite x15 (vence em 3 dias) = R$ 45,00",
    "geral: 1 produto(s)",
    "perecivel: 2 produto(s)",
    "total: R$ 670,00",
]


def test_projeto_de_classes_em_varios_arquivos(tmp_path):
    r = _rodar("estoque/principal.guru")
    assert r.returncode == 0, r.stdout
    assert r.stdout.splitlines() == ESTOQUE + ["5 movimentos, 0 falha(s)"]

    saida = tmp_path / "estoque.txt"
    r = _rodar("estoque/principal.guru", str(saida), cwd=tmp_path)  # de outra pasta
    assert (r.returncode, r.stdout) == (0, "5 movimentos, 0 falha(s)\n")
    assert saida.read_text(encoding="utf-8").splitlines() == ESTOQUE


def test_projeto_de_classes_confere_tipos_entre_modulos(tmp_path):
    for nome in ("modelos.guru", "deposito.guru"):
        _escrever(
            tmp_path / nome, (PASTA / "estoque" / nome).read_text(encoding="utf-8")
        )
    programa = _escrever(
        tmp_path / "ruim.guru",
        'importar "deposito.guru" como deposito;\n'
        "deposito.Deposito d = deposito.Deposito();\n"
        'd.cadastrar("nao e produto");\n',
    )
    r = subprocess.run(
        [sys.executable, "-m", "gurudev.cli", "run", str(programa)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "PYTHONPATH": str(RAIZ), "PYTHONIOENCODING": "utf-8"},
    )
    assert r.returncode == 1
    assert "parametro 'produto' de 'cadastrar' e modelos.Produto" in r.stdout
    assert f"em {programa}, linha 3" in r.stdout


# ---------------------------------------------------------------- algoritmos


def test_algoritmos_com_lista_fixa():
    r = _rodar("algoritmos.guru")
    assert r.returncode == 0, r.stdout
    assert r.stdout.splitlines() == [
        "entrada:   34 -7 12 99 0 12 5 71 -20 8",
        "ordenados: -20 -7 0 5 8 12 12 34 71 99",
        "posicao de -20: 0",
        "posicao de 12: 5",
        "posicao de 1000: -1",
        "4 rainhas: 2 solucoes",
        "5 rainhas: 10 solucoes",
        "6 rainhas: 4 solucoes",
    ]


@pytest.mark.parametrize(
    "numeros",
    [
        [5],
        [2, 1],
        [3, 3, 3],
        [9, -1, 4, 4, 0, -30, 12, 7],
        list(range(40, 0, -1)),
        [(i * 7919) % 101 - 50 for i in range(60)],
    ],
)
def test_ordenacao_rapida_igual_a_sorted(numeros):
    r = _rodar("algoritmos.guru", *[str(n) for n in numeros])
    assert r.returncode == 0, r.stdout
    linhas = r.stdout.splitlines()
    ordenados = sorted(numeros)
    assert linhas[1] == "ordenados: " + " ".join(str(n) for n in ordenados)
    # com valores repetidos, qualquer posicao que guarde o alvo e correta
    achada = int(linhas[2].split(": ")[1])
    assert ordenados[achada] == ordenados[0]
    if 12 not in numeros:
        assert linhas[3] == "posicao de 12: -1"
    else:
        assert ordenados[int(linhas[3].split(": ")[1])] == 12


@pytest.mark.parametrize("ruim", ["x", "1.5", "-", ""])
def test_algoritmos_argumento_invalido(ruim):
    r = _rodar("algoritmos.guru", "3", ruim)
    assert r.returncode == 2
    assert f"nao e inteiro: {ruim}" in r.stdout
