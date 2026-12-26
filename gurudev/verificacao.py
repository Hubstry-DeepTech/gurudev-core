"""
GuruDev — verificacao estatica: `gurudev check arquivo.guru`.

Confere, sem executar o programa:
- a sintaxe do arquivo e de cada modulo que ele importa;
- se cada arquivo importado existe e termina em .guru;
- se ha importacao circular;
- se `importar` aparece so no nivel do arquivo;
- se as coordenadas da GuruMatrix declaradas nas sobrescritas pertencem
  aos eixos.

Nada do programa roda: nenhuma saida, nenhum arquivo lido alem dos .guru.
"""

import contextlib
import io
import os
from dataclasses import dataclass, field
from typing import List

from .ast_nodes import Bloco, Importacao, Node
from .gurumatrix import validar as validar_matriz


@dataclass
class Problema:
    arquivo: str
    linha: int
    mensagem: str
    tipo: str = "erro"  # erro | aviso

    def texto(self):
        onde = f"{self.arquivo}:{self.linha}" if self.linha else self.arquivo
        return f"{onde}: {self.tipo}: {self.mensagem}"


@dataclass
class Resultado:
    arquivos: List[str] = field(default_factory=list)
    problemas: List[Problema] = field(default_factory=list)
    avisos: List[Problema] = field(default_factory=list)
    arvores: dict = field(default_factory=dict)  # caminho -> AST

    @property
    def ok(self):
        return not self.problemas


def analisar_fonte(fonte):
    """(ast, erros) sem imprimir os diagnosticos do analisador."""
    from .parser import parse_com_erros

    with contextlib.redirect_stdout(io.StringIO()):
        return parse_com_erros(fonte)


def _filhos(no):
    for campo in getattr(type(no), "__dataclass_fields__", {}):
        valor = getattr(no, campo, None)
        if isinstance(valor, Node):
            yield valor
        elif isinstance(valor, (list, tuple)):
            for item in valor:
                if isinstance(item, Node):
                    yield item


def importacoes(ast):
    """(no, no_nivel_do_arquivo) de cada `importar` do programa."""
    achadas = []

    def visitar(no, nivel_do_arquivo):
        if isinstance(no, Importacao):
            achadas.append((no, nivel_do_arquivo))
            return
        for filho in _filhos(no):
            visitar(filho, False)

    for elemento in ast.elementos:
        if isinstance(elemento, Bloco):
            # o codigo de um [bloco] roda no nivel do arquivo
            for oracao in elemento.codigo:
                visitar(oracao, True)
            for outro in _filhos(elemento):
                if not any(outro is o for o in elemento.codigo):
                    visitar(outro, False)
        else:
            visitar(elemento, True)
    return achadas


def verificar_arquivo(caminho):
    """Confere o arquivo e, recursivamente, os modulos que ele importa."""
    resultado = Resultado()
    vistos = set()

    def conferir(caminho_arquivo, pilha):
        real = os.path.realpath(caminho_arquivo)
        if real in vistos:
            return
        vistos.add(real)
        resultado.arquivos.append(caminho_arquivo)
        try:
            with open(caminho_arquivo, "r", encoding="utf-8", newline="") as f:
                fonte = f.read()
        except UnicodeDecodeError:
            resultado.problemas.append(
                Problema(caminho_arquivo, 0, "o arquivo nao esta em UTF-8")
            )
            return
        except OSError:
            resultado.problemas.append(
                Problema(caminho_arquivo, 0, "nao foi possivel ler o arquivo")
            )
            return
        ast, erros = analisar_fonte(fonte)
        for erro in erros:
            resultado.problemas.append(
                Problema(
                    caminho_arquivo,
                    erro.get("linha") or 0,
                    erro.get("mensagem") or "erro de sintaxe",
                )
            )
        if ast is None:
            if not erros:
                resultado.problemas.append(
                    Problema(caminho_arquivo, 0, "arquivo vazio ou sem oracoes")
                )
            return
        resultado.arvores[caminho_arquivo] = ast
        for fora in validar_matriz(ast, caminho_arquivo):
            resultado.problemas.append(
                Problema(caminho_arquivo, fora.linha or 0, str(fora))
            )
        base = os.path.dirname(caminho_arquivo)
        for no, no_nivel in importacoes(ast):
            if not no_nivel:
                resultado.problemas.append(
                    Problema(
                        caminho_arquivo,
                        no.lineno,
                        "importar so pode aparecer no nivel do arquivo",
                    )
                )
                continue
            if not no.caminho.endswith(".guru"):
                resultado.problemas.append(
                    Problema(
                        caminho_arquivo,
                        no.lineno,
                        f"importar: esperado arquivo .guru, recebeu '{no.caminho}'",
                    )
                )
                continue
            alvo = os.path.normpath(os.path.join(base, no.caminho))
            alvo_real = os.path.realpath(alvo)
            if alvo_real in pilha:
                ciclo = pilha[pilha.index(alvo_real) :] + [alvo_real]
                nomes = " -> ".join(os.path.basename(c) for c in ciclo)
                resultado.problemas.append(
                    Problema(
                        caminho_arquivo, no.lineno, f"importacao circular: {nomes}"
                    )
                )
                continue
            if not os.path.isfile(alvo):
                resultado.problemas.append(
                    Problema(
                        caminho_arquivo,
                        no.lineno,
                        f"importar: arquivo nao encontrado: '{no.caminho}'",
                    )
                )
                continue
            conferir(alvo, pilha + [alvo_real])

    conferir(caminho, [os.path.realpath(caminho)])
    return resultado
