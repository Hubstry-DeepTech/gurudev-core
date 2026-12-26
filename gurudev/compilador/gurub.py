"""
Serializador do formato de bytecode GuruByte (.gurub) v0.1.1.

Formato textual UTF-8 estruturado em 5 secoes canonicas ([HEADER], [CONTEXT],
[CONSTANTS], [CODEBLOCKS], [FOOTER]), sem uso de pickle, eval ou exec.
Linhas sao separadas exclusivamente por '\\n'.
O rodape registra Checksum (SHA-256) e Authorship (sem chamar autoria de assinatura).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any, Optional, Union

from .. import __version__ as GURUDEV_VERSION
from ..erros import GuruDevError
from .ir import BlocoCodigo, Instrucao, ModuloGurub

GURUB_MAGIC = "GURU"
GURUB_VERSAO = "0.1.1"
GURUB_ENCODING = "UTF-8"
GURUB_COMPILADOR = "GuruCompiler v0.3 (GuruMatrix 5D Ready)"
AUTORIA_PADRAO = "Hubstry-DeepTech / GuruDev"

MAX_DIGITOS_INT = 4_300
_LIMITE_INT_ABS = 10**MAX_DIGITOS_INT


def caminho_gurub_padrao(caminho_fonte: Union[str, Path]) -> Path:
    """Devolve o caminho .gurub ao lado do fonte, com o mesmo nome."""
    return Path(caminho_fonte).with_suffix(".gurub")


def excede_limite_digitos_int(valor: int) -> bool:
    """Verifica sem chamar str() se um inteiro tem mais de MAX_DIGITOS_INT digitos."""
    return abs(valor) >= _LIMITE_INT_ABS


def _serializar_constante(valor: Any) -> str:
    if valor is None:
        return "null"
    if isinstance(valor, bool):
        return "bool true" if valor else "bool false"
    if isinstance(valor, int):
        if excede_limite_digitos_int(valor):
            raise GuruDevError(
                f"literal inteiro excede o limite de {MAX_DIGITOS_INT} dígitos"
            )
        return f"int {valor}"
    if isinstance(valor, float):
        if not math.isfinite(valor):
            raise GuruDevError("constante Float nao finita nao suportada em .gurub")
        return f"float {repr(valor)}"
    if isinstance(valor, str):
        return "str " + json.dumps(valor, ensure_ascii=False)
    raise GuruDevError(
        f"tipo de constante nao suportado em .gurub: {type(valor).__name__}"
    )


def _serializar_cabecalho_bloco(bloco: BlocoCodigo) -> str:
    meta: dict[str, Any] = {
        "tipo": bloco.tipo,
        "nome": bloco.nome,
    }
    if bloco.tipo == "funcao":
        meta["parametros"] = [
            {
                "nome": p.nome,
                "tipo": p.tipo,
                "padrao_bloco": p.padrao_bloco,
            }
            for p in bloco.parametros
        ]
        meta["tipo_retorno"] = bloco.tipo_retorno
        meta["caso"] = bloco.caso_gramatical
    return json.dumps(meta, ensure_ascii=False, separators=(",", ":"))


def _serializar_operando(instr: Instrucao) -> str:
    op = instr.opcode
    val = instr.operando
    if val is None:
        return ""
    if op == "LOAD":
        return f"K{int(val):04d}"
    if op in ("JUMP", "JUMP_IF_FALSE", "JUMP_IF_TRUE", "ITER_NEXT"):
        return f"{int(val):04d}"
    return json.dumps(val, ensure_ascii=False, separators=(",", ":"))


def calcular_sha256_corpo(texto_sem_footer: str) -> str:
    """Calcula SHA-256 hex minusculo sobre o conteudo UTF-8 antes de [FOOTER]."""
    return hashlib.sha256(texto_sem_footer.encode("utf-8")).hexdigest()


def _limpar_campo_linha(texto: Optional[str], padrao: str) -> str:
    """Remove apenas '\\n' (preservando separadores Unicode) e espacos/tabs ASCII."""
    if texto is None:
        return padrao
    limpo = texto.replace("\n", " ").strip(" \t")
    return limpo if limpo else padrao


def serializar_gurub(modulo: ModuloGurub) -> str:
    """Serializa um ModuloGurub para o formato textual .gurub v0.1.1 com SHA-256."""
    linhas: list[str] = []

    # 1. [HEADER]
    linhas.append("[HEADER]")
    linhas.append(f"Signature: {GURUB_MAGIC}")
    linhas.append(f"Version: {modulo.versao}")
    linhas.append(f"Encoding: {GURUB_ENCODING}")
    linhas.append(f"Compiler: {GURUB_COMPILADOR}")
    if modulo.fonte:
        nome_fonte = Path(modulo.fonte).name.replace("\n", " ")
        linhas.append(f"Source: {nome_fonte}")
    linhas.append("")

    # 2. [CONTEXT]
    linhas.append("[CONTEXT]")
    linhas.append("Format: GuruMatrix5D-Sparse")
    linhas.append(f"Coordinates: {len(modulo.coordenadas)}")
    for idx, coord in enumerate(modulo.coordenadas):
        payload = json.dumps(
            coord.para_dict(incluir_rotulos=False),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        linhas.append(f"C{idx:04d}: {payload}")
    linhas.append("")

    # 3. [CONSTANTS]
    linhas.append("[CONSTANTS]")
    for idx, const in enumerate(modulo.constantes):
        linhas.append(f"K{idx:04d}: {_serializar_constante(const)}")
    linhas.append("")

    # 4. [CODEBLOCKS]
    linhas.append("[CODEBLOCKS]")
    for bloco in modulo.blocos:
        linhas.append(
            f"BLOCK {bloco.id_bloco:04d}: {_serializar_cabecalho_bloco(bloco)}"
        )
        for pc, instr in enumerate(bloco.instrucoes):
            op_txt = _serializar_operando(instr)
            meio = f"{instr.opcode} {op_txt}" if op_txt else instr.opcode
            linhas.append(
                f"  {pc:04d}: {meio} @L{instr.linha} @C{instr.coordenada_id:04d}"
            )
    linhas.append("")

    corpo = "\n".join(linhas) + "\n"
    digest = calcular_sha256_corpo(corpo)
    modulo.checksum = digest

    # 5. [FOOTER] — traz Authorship e SHA-256, sem chamar autoria de assinatura.
    # Preserva separadores Unicode (U+2028, U+2029, U+0085, etc.) em Authorship.
    autoria_limpa = _limpar_campo_linha(modulo.autoria, AUTORIA_PADRAO)
    rodape = "\n".join(
        [
            "[FOOTER]",
            f"Checksum: SHA256-{digest}",
            f"Authorship: {autoria_limpa}",
            f"Compiled With: GuruDev.v({GURUDEV_VERSION})",
            "MatrixVersion: GuruMatrix[5D]",
            "",
        ]
    )
    return corpo + rodape


def escrever_gurub(modulo: ModuloGurub, caminho_destino: Union[str, Path]) -> Path:
    """Serializa e grava o modulo .gurub de forma atomica (UTF-8 binario)."""
    destino = Path(caminho_destino)
    dados = serializar_gurub(modulo).encode("utf-8")
    tmp_path: Union[str, None] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destino.parent,
            prefix=f".{destino.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp:
            tmp_path = tmp.name
            tmp.write(dados)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_path, destino)
        tmp_path = None
    finally:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    return destino
