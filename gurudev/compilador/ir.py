"""
Representacao Intermediaria (IR) e conjunto de instrucoes do GuruByte (.gurub).

Reaproveita os opcodes da especificacao GuruInstructionSet v0.1.1 (LOAD, COMPARE,
JUMP, CALL, RETURN) e define os acrescimos necessarios para execucao completa
em maquina virtual de pilha, documentados em docs/GVM_IMPLEMENTACAO.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

from ..gurumatrix import Coordenada5D

# Opcodes oriundos da especificacao GuruInstructionSet v0.1.1
OPCODES_SPEC_V011 = frozenset(
    {
        "LOAD",
        "COMPARE",
        "JUMP",
        "CALL",
        "RETURN",
    }
)

# Acrescimos a especificacao para a maquina virtual de pilha da linguagem GuruDev
OPCODES_ACRESCIMO = frozenset(
    {
        "POP",
        "TO_BOOL",
        "ENTER_SCOPE",
        "EXIT_SCOPE",
        "DECL_VAR",
        "LOAD_VAR",
        "LOAD_IDENT",
        "STORE_VAR",
        "DECL_FUNC",
        "BINARY_OP",
        "UNARY_OP",
        "JUMP_IF_FALSE",
        "JUMP_IF_TRUE",
        "ITER_INIT",
        "ITER_NEXT",
        "ITER_POP",
        "FLOW_ERROR",
        "BUILD_ARRAY",
        "BUILD_OBJECT",
        "LOAD_INDEX",
        "CHECK_IMMUTABLE",
        "CHECK_INDEX_WRITE",
        "STORE_INDEX",
        "LOAD_PROP",
        "LOAD_PROP_VAR",
        "STORE_PROP",
        "RESOLVE_CALLABLE",
        "CHECK_METHOD_NAME",
        "LOAD_METHOD_RECEIVER",
        "CALL_METHOD",
        "HALT",
    }
)

OPCODES_VALIDOS = OPCODES_SPEC_V011 | OPCODES_ACRESCIMO

OPERADORES_BINARIOS = frozenset({"+", "-", "*", "/", "%"})
OPERADORES_COMPARACAO = frozenset({"==", "!=", "<", ">", "<=", ">="})
OPERADORES_UNARIOS = frozenset({"-", "!"})
CASOS_GRAMATICAIS = frozenset({"VOC", "NOM", "ACU", "DAT", "GEN", "INS", "LOC", "ABL"})
TIPOS_BLOCO = frozenset({"modulo", "funcao", "padrao"})


@dataclass(frozen=True)
class Instrucao:
    """Instrucao de bytecode com rastreamento de linha e coordenada 5D."""

    opcode: str
    operando: Any = None
    linha: int = 0
    coordenada_id: int = 0


@dataclass(frozen=True)
class ParametroIR:
    """Metadados de um parametro de funcao compilada."""

    nome: str
    tipo: str = ""
    padrao_bloco: Optional[int] = None


@dataclass
class BlocoCodigo:
    """Bloco executavel: modulo principal (0), corpo de funcao ou valor padrao."""

    id_bloco: int
    tipo: str  # "modulo" | "funcao" | "padrao"
    nome: str
    instrucoes: List[Instrucao] = field(default_factory=list)
    parametros: Tuple[ParametroIR, ...] = ()
    tipo_retorno: Optional[str] = None
    caso_gramatical: Optional[str] = None


@dataclass
class ModuloGurub:
    """Representacao em memoria de um modulo compilado .gurub."""

    versao: str
    coordenadas: List[Coordenada5D]
    constantes: List[Any]
    blocos: List[BlocoCodigo]
    fonte: Optional[str] = None
    autoria: str = "Hubstry-DeepTech / GuruDev"
    checksum: Optional[str] = None

    def coordenada_da_instrucao(self, instr: Instrucao) -> Coordenada5D:
        return self.coordenadas[instr.coordenada_id]
