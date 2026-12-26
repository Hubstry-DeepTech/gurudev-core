"""
Comandos da GuruMatrix, Compilador e GVM para integracao com a CLI.

Fornece:
  - cmd_matriz(args) -> int
  - cmd_compilar(args) -> int
  - cmd_executar(args) -> int

Cada comando recebe a lista de argumentos apos o subcomando, trata todos os
erros sem deixar excecoes cruas do Python chegarem ao usuario e devolve o
codigo de saida inteiro.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .compilador import (
    AUTORIA_PADRAO,
    ErroCompilacao,
    caminho_gurub_padrao,
    compilar_arquivo,
)
from .erros import GuruDevError
from .gurumatrix import ErroGuruMatrix, extrair_matriz
from .gvm import GVM, ErroCarregamentoGurub, carregar_gurub
from .parser import parse_com_erros


def _erro(msg: str) -> int:
    print(f"gurudev: {msg}", file=sys.stderr)
    return 1


def _extrair_valor_opcao(
    args: Sequence[str], indice: int, opcao: str
) -> Tuple[str, int]:
    if indice + 1 >= len(args):
        raise GuruDevError(f"opcao '{opcao}' exige um valor")
    return args[indice + 1], indice + 2


# ============================================================
# 1. cmd_matriz(args)
# ============================================================


def _ajuda_matriz() -> None:
    print("Uso: gurudev matriz <arquivo.guru> [opcoes]")
    print("Opcoes:")
    print("  --json                  Saida em formato JSON")
    print("  --celula                Exige correspondencia exata de celula 5D")
    print("  --ontologia VALOR       Filtra por categoria ontologica (i)")
    print("  --campo VALOR           Filtra por campo/relacao semantica (j)")
    print("  --hermeneutica VALOR    Filtra por nivel hermeneutico (k)")
    print("  --tempo VALOR           Filtra por tempo de execucao (t)")
    print("  --paradigma VALOR       Filtra por paradigma (l)")
    print("  -h, --help              Mostra esta ajuda")


def cmd_matriz(args: Sequence[str]) -> int:
    """Analisa a GuruMatrix 5D de um arquivo .guru e exibe tabela ou JSON."""
    lista = list(args)
    if not lista or "-h" in lista or "--help" in lista:
        _ajuda_matriz()
        return 0 if ("-h" in lista or "--help" in lista) else 1

    formato_json = False
    modo_celula = False
    filtros: Dict[str, str] = {}
    caminho: Optional[str] = None

    opcoes_valor = {
        "--ontologia": "ontologia",
        "--campo": "campo",
        "--hermeneutica": "hermeneutica",
        "--tempo": "tempo",
        "--paradigma": "paradigma",
    }

    i = 0
    try:
        while i < len(lista):
            tok = lista[i]
            if tok == "--json":
                formato_json = True
                i += 1
            elif tok == "--celula":
                modo_celula = True
                i += 1
            elif tok in opcoes_valor:
                val, i = _extrair_valor_opcao(lista, i, tok)
                filtros[opcoes_valor[tok]] = val
            elif tok.startswith("-"):
                return _erro(f"opcao desconhecida em matriz: '{tok}'")
            elif caminho is None:
                caminho = tok
                i += 1
            else:
                return _erro(f"argumento inesperado em matriz: '{tok}'")

        if not caminho:
            return _erro("especifique um arquivo .guru")

        arq = Path(caminho)
        if not arq.is_file():
            return _erro(f"arquivo '{caminho}' nao encontrado")
        if arq.suffix != ".guru":
            return _erro(f"esperado arquivo .guru, recebeu '{caminho}'")

        codigo = arq.read_text(encoding="utf-8")
        ast, erros = parse_com_erros(codigo, debug=False)
        if erros or ast is None:
            msg = erros[0].get("mensagem", "erro de sintaxe") if erros else "AST vazia"
            return _erro(f"falha no parsing: {msg}")

        matriz = extrair_matriz(ast)
        if modo_celula:
            registros = matriz.consultar_celula(**filtros)
        elif filtros:
            registros = matriz.consultar_plano(**filtros)
        else:
            registros = None

        if formato_json:
            if registros is None:
                print(matriz.formatar_json())
            else:
                payload = {
                    "versao": "GuruMatrix[5D]",
                    "modo_consulta": "celula" if modo_celula else "plano",
                    "filtros": filtros,
                    "total_encontrado": len(registros),
                    "registros": [r.para_dict() for r in registros],
                }
                print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(matriz.formatar_tabela(registros=registros))
        return 0
    except (ErroGuruMatrix, GuruDevError) as exc:
        return _erro(str(exc))
    except OSError as exc:
        return _erro(f"erro de leitura/escrita: {exc.strerror or exc}")
    except Exception as exc:
        return _erro(f"erro inesperado em matriz: {exc}")


# ============================================================
# 2. cmd_compilar(args)
# ============================================================


def _ajuda_compilar() -> None:
    print("Uso: gurudev compilar <arquivo.guru> [opcoes]")
    print("Opcoes:")
    print("  -o, --saida CAMINHO     Caminho do .gurub (padrao: ao lado do fonte)")
    print("  --autoria TEXTO         Texto de Authorship gravado no rodape")
    print("  -h, --help              Mostra esta ajuda")


def cmd_compilar(args: Sequence[str]) -> int:
    """Compila um arquivo .guru para .gurub ao lado do fonte (ou em --saida)."""
    lista = list(args)
    if not lista or "-h" in lista or "--help" in lista:
        _ajuda_compilar()
        return 0 if ("-h" in lista or "--help" in lista) else 1

    caminho: Optional[str] = None
    saida: Optional[str] = None
    autoria: str = AUTORIA_PADRAO

    i = 0
    try:
        while i < len(lista):
            tok = lista[i]
            if tok in ("-o", "--saida"):
                saida, i = _extrair_valor_opcao(lista, i, tok)
            elif tok == "--autoria":
                autoria, i = _extrair_valor_opcao(lista, i, tok)
            elif tok.startswith("-"):
                return _erro(f"opcao desconhecida em compilar: '{tok}'")
            elif caminho is None:
                caminho = tok
                i += 1
            else:
                return _erro(f"argumento inesperado em compilar: '{tok}'")

        if not caminho:
            return _erro("especifique um arquivo .guru")

        arq = Path(caminho)
        if not arq.is_file():
            return _erro(f"arquivo '{caminho}' nao encontrado")
        if arq.suffix != ".guru":
            return _erro(f"esperado arquivo .guru, recebeu '{caminho}'")

        destino_esperado = Path(saida) if saida else caminho_gurub_padrao(arq)
        destino, modulo = compilar_arquivo(
            arq, caminho_saida=destino_esperado, autoria=autoria
        )
        print(f"Compilado: {destino} (SHA256-{modulo.checksum})")
        return 0
    except (ErroCompilacao, ErroGuruMatrix, GuruDevError) as exc:
        return _erro(str(exc))
    except OSError as exc:
        return _erro(f"erro de leitura/escrita: {exc.strerror or exc}")
    except Exception as exc:
        return _erro(f"erro inesperado ao compilar: {exc}")


# ============================================================
# 3. cmd_executar(args)
# ============================================================


def _ajuda_executar() -> None:
    print("Uso: gurudev executar <arquivo.gurub> [opcoes] [-- args_do_programa...]")
    print("Opcoes:")
    print("  --rastro                Exibe resumo do rastreio na GuruMatrix")
    print("  --max-recursao N        Limite de profundidade de chamadas na GVM")
    print("  -h, --help              Mostra esta ajuda")


def cmd_executar(args: Sequence[str]) -> int:
    """Carrega com seguranca e executa um arquivo .gurub na GVM."""
    lista = list(args)
    if not lista or lista[0] in ("-h", "--help"):
        _ajuda_executar()
        return 0 if (lista and lista[0] in ("-h", "--help")) else 1

    caminho: Optional[str] = None
    rastrear = False
    max_recursao: Optional[int] = None
    args_programa: List[str] = []

    i = 0
    try:
        while i < len(lista):
            tok = lista[i]
            if tok == "--":
                args_programa.extend(lista[i + 1 :])
                break
            if caminho is not None:
                # Apos o caminho do .gurub, aceita flags da GVM antes de '--' ou
                # argumentos do programa se nao comecarem com flag conhecida.
                if tok == "--rastro":
                    rastrear = True
                    i += 1
                elif tok == "--max-recursao":
                    val, i = _extrair_valor_opcao(lista, i, tok)
                    if not val.isdigit() or int(val) <= 0:
                        return _erro("--max-recursao exige inteiro positivo")
                    max_recursao = int(val)
                elif tok in ("-h", "--help"):
                    _ajuda_executar()
                    return 0
                else:
                    args_programa.append(tok)
                    i += 1
            else:
                if tok == "--rastro":
                    rastrear = True
                    i += 1
                elif tok == "--max-recursao":
                    val, i = _extrair_valor_opcao(lista, i, tok)
                    if not val.isdigit() or int(val) <= 0:
                        return _erro("--max-recursao exige inteiro positivo")
                    max_recursao = int(val)
                elif tok.startswith("-"):
                    return _erro(f"opcao desconhecida em executar: '{tok}'")
                else:
                    caminho = tok
                    i += 1

        if not caminho:
            return _erro("especifique um arquivo .gurub")

        arq = Path(caminho)
        if not arq.is_file():
            return _erro(f"arquivo '{caminho}' nao encontrado")
        if arq.suffix != ".gurub":
            return _erro(f"esperado arquivo .gurub, recebeu '{caminho}'")

        modulo = carregar_gurub(arq)
        vm = GVM(max_recursao=max_recursao, rastrear=rastrear)
        resultado = vm.executar(modulo, argumentos=args_programa)

        if rastrear:
            print(
                f"[GVM] instrucoes={resultado.instrucoes_executadas} "
                f"celulas_visitadas={len(resultado.contagem_coordenadas)}",
                file=sys.stderr,
            )
        return resultado.codigo_saida
    except (ErroCarregamentoGurub, GuruDevError) as exc:
        return _erro(str(exc))
    except OSError as exc:
        return _erro(f"erro de leitura: {exc.strerror or exc}")
    except Exception as exc:
        return _erro(f"erro inesperado na execucao: {exc}")
