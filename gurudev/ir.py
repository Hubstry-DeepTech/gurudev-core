"""
GuruDev — representacao intermediaria (IR) do compilador.

A IR e o que o compilador produz, o que o arquivo .gurub guarda e o que a
maquina virtual (GVM) executa. Um programa e uma lista de blocos de codigo;
cada bloco e uma lista de instrucoes para uma maquina de pilha. Cada
instrucao guarda a linha do fonte e a coordenada da GuruMatrix do bloco
`[bloco]` em que foi escrita (ou nenhuma).

Indices (constantes, blocos, coordenadas, alvos de salto) contam a partir de
zero em memoria e a partir de 1 no arquivo .gurub. Os indices dos eixos da
GuruMatrix contam sempre a partir de 1.

Este modulo tambem traz o verificador (`verificar`), usado pelo compilador
sobre o que ele mesmo gera e pelo carregador sobre o que le do disco: operandos,
alvos de salto e profundidade da pilha sao conferidos antes de qualquer
execucao.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .erros import GuruDevError
from . import gurumatrix as _gm

VERSAO_FORMATO = "0.1.1"

# Limites aceitos pelo verificador (protegem quem carrega um .gurub alheio).
MAX_CONSTANTES = 100_000
MAX_BLOCOS = 20_000
MAX_INSTRUCOES_POR_BLOCO = 500_000
MAX_INSTRUCOES = 2_000_000
MAX_COORDENADAS = 20_000
MAX_PARADIGMAS = 5_000
MAX_PARAMETROS = 255
MAX_ARGUMENTOS = 255
MAX_ELEMENTOS = 65_535
MAX_PILHA = 4_096
MAX_ITERADORES = 256  # para-cada aninhados num mesmo bloco
MAX_TEXTO = 1_000_000

TIPO_PRINCIPAL = "MAIN"
TIPO_FUNCAO = "FUNC"
TIPO_EXPRESSAO = "EXPR"
TIPOS_DE_BLOCO = (TIPO_PRINCIPAL, TIPO_FUNCAO, TIPO_EXPRESSAO)

CASOS = ("NOM", "ACU", "DAT", "GEN", "INS", "LOC", "ABL", "VOC")


class ErroDeIR(GuruDevError):
    """Programa compilado invalido (IR ou .gurub malformado)."""


# ------------------------------------------------------------------ opcodes
#
# Operandos:
#   K  constante (qualquer tipo)        S  constante de texto
#   S? constante de texto ou ausente    N  quantidade (inteiro >= 0)
#   T  alvo de salto no mesmo bloco     B  bloco de funcao
#   C  coordenada da GuruMatrix         F1/F3 marcas (0..1 ou 0..3)
#   X  caso gramatical ou ausente
#
# Opcodes da especificacao GuruInstructionSet v0.1.1 usados aqui: LOAD, JUMP,
# CALL, RETURN e TAG. Os demais desta tabela sao acrescimos da v0.1 da GVM.
# Os outros opcodes da especificacao continuam reservados e sao recusados.

OPCODES = {
    # valores
    "LOAD": ("K",),
    "LOAD_NAME": ("S",),
    "LOAD_VAR": ("S",),
    "DECLARE": ("S", "S?", "F3", "X"),
    "STORE": ("S", "F1", "X"),
    "POP": (),
    # operadores
    "ADD": (),
    "SUB": (),
    "MUL": (),
    "DIV": (),
    "MOD": (),
    "EQ": (),
    "NE": (),
    "LT": (),
    "GT": (),
    "LE": (),
    "GE": (),
    "NEG": (),
    "NOT": (),
    "TO_BOOL": (),
    # fluxo
    "JUMP": ("T",),
    "JUMP_IF_FALSE": ("T",),
    "AND_JUMP": ("T",),
    "OR_JUMP": ("T",),
    "PUSH_SCOPE": (),
    "POP_SCOPE": (),
    "ITER": (),
    "FOR_NEXT": ("T",),
    "RAISE": ("S",),
    "HALT": (),
    # listas e objetos
    "BUILD_LIST": ("N",),
    "NEW_OBJECT": (),
    "CHECK_KEY": (),
    "SET_ENTRY": (),
    "GET_INDEX": (),
    "CHECK_INDEX": (),
    "SET_INDEX": (),
    "GET_PROP": ("S",),
    "SET_PROP": ("S", "S?"),
    "CHECK_CONST": ("S",),
    # funcoes e metodos
    "DEFINE": ("B", "F1"),
    "RESOLVE": ("S", "F1"),
    "CALL": ("N", "X"),
    "CALL_METHOD": ("S", "N", "S?", "S?"),
    "RETURN": (),
    # GuruMatrix
    "TAG": ("C",),
}

OPCODES_DA_ESPECIFICACAO = ("LOAD", "JUMP", "CALL", "RETURN", "TAG")
OPCODES_ACRESCIDOS = tuple(
    sorted(nome for nome in OPCODES if nome not in OPCODES_DA_ESPECIFICACAO)
)
# Opcodes da especificacao v0.1.1 sem implementacao na GVM v0.1.
OPCODES_RESERVADOS = (
    "DISPLAY",
    "ECHO",
    "SAVE",
    "MAP_TO",
    "BIND",
    "TRANSLATE",
    "EVALUATE",
    "APPLY",
    "IF",
    "COMPARE",
    "PARALLELIZE",
    "COMPENSATE",
    "EXPORT",
    "IMPORT",
    "TRANSCODE",
    "INTEROP_MAP",
    "EMOTE",
    "TRACE",
    "CLONE",
    "MATRIX_LOOKUP",
    "MATRIX_ROUTE",
    "ANNOTATE",
    "MENTOR_HINT",
)

BINARIOS = {
    "ADD": "+",
    "SUB": "-",
    "MUL": "*",
    "DIV": "/",
    "MOD": "%",
    "EQ": "==",
    "NE": "!=",
    "LT": "<",
    "GT": ">",
    "LE": "<=",
    "GE": ">=",
}
OPCODE_DO_OPERADOR = {simbolo: nome for nome, simbolo in BINARIOS.items()}
UNARIOS = {"NEG": "-", "NOT": "!"}

TERMINADORES = frozenset({"RETURN", "RAISE", "HALT", "JUMP"})

# (retira, coloca) na pilha, seguindo adiante. Os que dependem de operando
# estao em `efeito`.
_EFEITO_FIXO = {
    "LOAD": (0, 1),
    "LOAD_NAME": (0, 1),
    "LOAD_VAR": (0, 1),
    "DECLARE": (1, 0),
    "STORE": (1, 0),
    "POP": (1, 0),
    "NEG": (1, 1),
    "NOT": (1, 1),
    "TO_BOOL": (1, 1),
    "JUMP": (0, 0),
    "JUMP_IF_FALSE": (1, 0),
    "AND_JUMP": (1, 0),
    "OR_JUMP": (1, 0),
    "PUSH_SCOPE": (0, 0),
    "POP_SCOPE": (0, 0),
    "ITER": (1, 1),
    "FOR_NEXT": (1, 2),
    "RAISE": (0, 0),
    "HALT": (0, 0),
    "NEW_OBJECT": (0, 1),
    "CHECK_KEY": (2, 2),
    "SET_ENTRY": (3, 1),
    "GET_INDEX": (2, 1),
    "CHECK_INDEX": (2, 2),
    "SET_INDEX": (3, 0),
    "GET_PROP": (1, 1),
    "SET_PROP": (2, 0),
    "CHECK_CONST": (0, 0),
    "DEFINE": (0, 0),
    "RESOLVE": (0, 1),
    "RETURN": (1, 0),
    "TAG": (0, 0),
}
for _nome in BINARIOS:
    _EFEITO_FIXO[_nome] = (2, 1)

# (retira, coloca) quando o salto e tomado.
_EFEITO_NO_SALTO = {
    "JUMP": (0, 0),
    "JUMP_IF_FALSE": (1, 0),
    "AND_JUMP": (1, 1),
    "OR_JUMP": (1, 1),
    "FOR_NEXT": (1, 0),
}


# ------------------------------------------------------------------ dados


@dataclass
class Instrucao:
    op: str
    args: Tuple = ()
    linha: int = 0  # linha do fonte; 0 e desconhecida
    herdada: bool = False  # a linha veio de um no que envolve este
    coord: Optional[int] = None  # indice em ProgramaIR.coordenadas


@dataclass
class ParametroIR:
    nome: int  # constante de texto
    tipo: Optional[int] = None  # constante de texto
    padrao: Optional[int] = None  # bloco EXPR com o valor padrao


@dataclass
class BlocoIR:
    tipo: str = TIPO_PRINCIPAL
    nome: Optional[int] = None  # FUNC: constante de texto
    retorno: Optional[int] = None  # FUNC: constante de texto
    parametros: List[ParametroIR] = field(default_factory=list)
    instrucoes: List[Instrucao] = field(default_factory=list)


@dataclass
class CoordenadaIR:
    """Coordenada de um [bloco]: indices a partir de 1; None e ausente."""

    indices: Tuple[Optional[int], ...] = (None, None, None, None, None)
    linha: int = 0
    anotacoes: Tuple[Tuple[str, str], ...] = ()

    def texto(self) -> str:
        partes = ("-" if n is None else str(n) for n in self.indices)
        return "GuruMatrix" + "".join(f"[{p}]" for p in partes)


@dataclass
class ProgramaIR:
    fonte: str = ""
    compilador: str = ""
    paradigmas: Tuple[str, ...] = _gm.PARADIGMAS_INICIAIS
    coordenadas: List[CoordenadaIR] = field(default_factory=list)
    constantes: List = field(default_factory=list)
    blocos: List[BlocoIR] = field(default_factory=list)
    autoria: Optional[str] = None

    def total_de_instrucoes(self) -> int:
        return sum(len(bloco.instrucoes) for bloco in self.blocos)

    def rotulos_da_coordenada(self, indice):
        """(i, j, k, t, l) em rotulos; None onde e ausente."""
        coord = self.coordenadas[indice]
        paradigmas = _gm.Paradigmas(self.paradigmas)
        return tuple(
            None if valor is None else _gm.rotulo_de(eixo, valor, paradigmas)
            for eixo, valor in zip(_gm.EIXOS, coord.indices)
        )


# ------------------------------------------------------------------ efeito


def efeito(instr):
    """(retira, coloca) na pilha quando a execucao segue para a proxima."""
    op = instr.op
    if op == "BUILD_LIST":
        return instr.args[0], 1
    if op == "CALL":
        return instr.args[0] + 1, 1
    if op == "CALL_METHOD":
        return instr.args[1] + 1, 1
    return _EFEITO_FIXO[op]


# ------------------------------------------------------------------ verificador


def _falha(mensagem, bloco=None, posicao=None):
    onde = ""
    if bloco is not None:
        onde = f" (bloco {bloco + 1}"
        if posicao is not None:
            onde += f", instrucao {posicao + 1}"
        onde += ")"
    return ErroDeIR(f"programa compilado invalido: {mensagem}{onde}")


def _eh_int(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _conferir_constantes(programa):
    if not isinstance(programa.constantes, list):
        raise _falha("tabela de constantes ausente")
    if len(programa.constantes) > MAX_CONSTANTES:
        raise _falha(f"mais de {MAX_CONSTANTES} constantes")
    for posicao, valor in enumerate(programa.constantes):
        if valor is None or isinstance(valor, (bool, int, float)):
            continue
        if isinstance(valor, str):
            if len(valor) > MAX_TEXTO:
                raise _falha(f"constante {posicao + 1}: texto longo demais")
            continue
        raise _falha(f"constante {posicao + 1}: tipo nao permitido")


def _conferir_contexto(programa):
    paradigmas = programa.paradigmas
    if not isinstance(paradigmas, tuple) or len(paradigmas) > MAX_PARADIGMAS:
        raise _falha("tabela de paradigmas invalida")
    iniciais = _gm.PARADIGMAS_INICIAIS
    if paradigmas[: len(iniciais)] != iniciais:
        raise _falha("os seis primeiros paradigmas nao sao os da GuruMatrix")
    vistos = set()
    for rotulo in paradigmas:
        if not isinstance(rotulo, str) or not rotulo or len(rotulo) > 200:
            raise _falha("paradigma invalido")
        if _gm.normalizar(rotulo) != rotulo or rotulo in vistos:
            raise _falha(f"paradigma fora da forma canonica ou repetido: {rotulo!r}")
        vistos.add(rotulo)
    if len(programa.coordenadas) > MAX_COORDENADAS:
        raise _falha(f"mais de {MAX_COORDENADAS} coordenadas")
    tamanhos = [_gm.tamanho_do_eixo(eixo) for eixo in "ijkt"] + [len(paradigmas)]
    for posicao, coord in enumerate(programa.coordenadas):
        nome = f"coordenada {posicao + 1}"
        if not isinstance(coord.indices, tuple) or len(coord.indices) != 5:
            raise _falha(f"{nome}: esperados cinco eixos")
        for eixo, valor, tamanho in zip(_gm.EIXOS, coord.indices, tamanhos):
            if valor is None:
                continue
            if not _eh_int(valor) or not 1 <= valor <= tamanho:
                raise _falha(f"{nome}: indice {valor!r} fora do eixo {eixo}")
        if not _eh_int(coord.linha) or coord.linha < 0:
            raise _falha(f"{nome}: linha invalida")
        for par in coord.anotacoes:
            if par[0] == "nivel" and par[1] in _gm.NIVEIS_ANOTACAO:
                continue
            if tuple(par) == ("clave", _gm.SEM_CAMPO):
                continue
            raise _falha(f"{nome}: anotacao desconhecida")


def _conferir_operando(programa, bloco, tipo, valor):
    """Mensagem de erro, ou None se o operando vale."""
    constantes = programa.constantes
    if tipo in ("K", "S", "S?"):
        if valor is None:
            return None if tipo == "S?" else "operando ausente"
        if not _eh_int(valor) or not 0 <= valor < len(constantes):
            return "constante inexistente"
        if tipo != "K" and not isinstance(constantes[valor], str):
            return "a constante deveria ser texto"
        return None
    if tipo == "X":
        if valor is None or valor in CASOS:
            return None
        return "caso gramatical desconhecido"
    if not _eh_int(valor):
        return "operando deveria ser inteiro"
    if tipo == "N":
        return None if 0 <= valor <= MAX_ELEMENTOS else "quantidade fora do limite"
    if tipo == "T":
        dentro = 0 <= valor < len(bloco.instrucoes)
        return None if dentro else "alvo de salto fora do bloco"
    if tipo == "B":
        if not 0 <= valor < len(programa.blocos):
            return "bloco inexistente"
        if programa.blocos[valor].tipo != TIPO_FUNCAO:
            return "o bloco nao e de funcao"
        return None
    if tipo == "C":
        dentro = 0 <= valor < len(programa.coordenadas)
        return None if dentro else "coordenada inexistente"
    if tipo == "F1":
        return None if valor in (0, 1) else "marca invalida"
    if tipo == "F3":
        return None if 0 <= valor <= 3 else "marca invalida"
    return "tipo de operando desconhecido"


def _conferir_instrucoes(programa, numero, bloco):
    instrucoes = bloco.instrucoes
    if not instrucoes:
        raise _falha("bloco sem instrucoes", numero)
    if len(instrucoes) > MAX_INSTRUCOES_POR_BLOCO:
        raise _falha("bloco com instrucoes demais", numero)
    for posicao, instr in enumerate(instrucoes):
        assinatura = OPCODES.get(instr.op)
        if assinatura is None:
            if instr.op in OPCODES_RESERVADOS:
                raise _falha(
                    f"opcode {instr.op} esta reservado e nao e executado pela "
                    "GVM v0.1",
                    numero,
                    posicao,
                )
            raise _falha(f"opcode desconhecido: {instr.op!r}", numero, posicao)
        if len(instr.args) != len(assinatura):
            raise _falha(
                f"{instr.op} espera {len(assinatura)} operando(s)", numero, posicao
            )
        for tipo, valor in zip(assinatura, instr.args):
            problema = _conferir_operando(programa, bloco, tipo, valor)
            if problema:
                raise _falha(f"{instr.op}: {problema}", numero, posicao)
        if not _eh_int(instr.linha) or instr.linha < 0:
            raise _falha("linha invalida", numero, posicao)
        if instr.coord is not None and (
            not _eh_int(instr.coord) or not 0 <= instr.coord < len(programa.coordenadas)
        ):
            raise _falha("coordenada inexistente", numero, posicao)
        if instr.op in ("CALL", "CALL_METHOD"):
            quantidade = instr.args[0] if instr.op == "CALL" else instr.args[1]
            if quantidade > MAX_ARGUMENTOS:
                raise _falha("argumentos demais", numero, posicao)
        if instr.op in ("GET_PROP", "CALL_METHOD"):
            if programa.constantes[instr.args[0]].startswith("_"):
                raise _falha("nome interno em acesso a membro", numero, posicao)
        if instr.op == "RETURN" and bloco.tipo == TIPO_PRINCIPAL:
            raise _falha("RETURN no bloco principal", numero, posicao)
        if instr.op == "HALT" and bloco.tipo != TIPO_PRINCIPAL:
            raise _falha("HALT fora do bloco principal", numero, posicao)
    if instrucoes[-1].op not in TERMINADORES:
        raise _falha("o bloco nao termina em RETURN, HALT, RAISE ou JUMP", numero)


def _conferir_pilha(numero, bloco):
    """Simula pilha, escopos e iteradores em todos os caminhos.

    `iteradores` guarda as posicoes da pilha ocupadas por iteradores, da mais
    funda para a mais alta. Assim, FOR_NEXT so passa com um iterador no topo,
    nenhuma outra instrucao usa um iterador como valor (so POP o descarta) e
    dois caminhos so se encontram com os iteradores nas mesmas posicoes.
    """
    instrucoes = bloco.instrucoes
    estado = [None] * len(instrucoes)  # (pilha, escopos, iteradores) na entrada
    pendentes = [(0, 0, 0, ())]
    while pendentes:
        posicao, pilha, escopos, iteradores = pendentes.pop()
        while True:
            visto = estado[posicao]
            if visto is not None:
                if visto != (pilha, escopos, iteradores):
                    raise _falha(
                        "pilha, escopos ou iteradores inconsistentes entre caminhos",
                        numero,
                        posicao,
                    )
                break
            estado[posicao] = (pilha, escopos, iteradores)
            instr = instrucoes[posicao]
            op = instr.op
            retira, coloca = efeito(instr)
            if pilha < retira:
                raise _falha(f"{op} com pilha insuficiente", numero, posicao)
            no_topo = bool(iteradores) and iteradores[-1] == pilha - 1
            if op == "FOR_NEXT":
                if not no_topo:
                    raise _falha("FOR_NEXT sem iterador no topo", numero, posicao)
            elif op == "POP" and no_topo:
                iteradores = iteradores[:-1]
            elif iteradores and iteradores[-1] >= pilha - retira:
                raise _falha(f"{op} usa um iterador como valor", numero, posicao)
            if op == "ITER":
                iteradores += (pilha - 1,)
                if len(iteradores) > MAX_ITERADORES:
                    raise _falha("iteradores demais", numero, posicao)
            if op == "PUSH_SCOPE":
                escopos += 1
                if escopos > MAX_PILHA:
                    raise _falha("escopos demais", numero, posicao)
            elif op == "POP_SCOPE":
                if escopos == 0:
                    raise _falha("POP_SCOPE sem escopo aberto", numero, posicao)
                escopos -= 1
            if op in _EFEITO_NO_SALTO:
                sai, entra = _EFEITO_NO_SALTO[op]
                restantes = iteradores[:-1] if op == "FOR_NEXT" else iteradores
                pendentes.append(
                    (instr.args[0], pilha - sai + entra, escopos, restantes)
                )
            if op in TERMINADORES:
                break
            pilha = pilha - retira + coloca
            if pilha > MAX_PILHA:
                raise _falha("pilha passa do limite", numero, posicao)
            posicao += 1
            if posicao >= len(instrucoes):
                raise _falha("execucao passa do fim do bloco", numero)


def verificar(programa):
    """Confere o programa inteiro. Levanta ErroDeIR no primeiro problema."""
    if not isinstance(programa, ProgramaIR):
        raise _falha("nao e um programa compilado")
    if not isinstance(programa.fonte, str) or len(programa.fonte) > 4096:
        raise _falha("nome do fonte invalido")
    if programa.autoria is not None and (
        not isinstance(programa.autoria, str) or len(programa.autoria) > 4096
    ):
        raise _falha("autoria invalida")
    _conferir_constantes(programa)
    _conferir_contexto(programa)
    blocos = programa.blocos
    if not blocos:
        raise _falha("nenhum bloco de codigo")
    if len(blocos) > MAX_BLOCOS:
        raise _falha(f"mais de {MAX_BLOCOS} blocos")
    if programa.total_de_instrucoes() > MAX_INSTRUCOES:
        raise _falha(f"mais de {MAX_INSTRUCOES} instrucoes")
    constantes = programa.constantes

    def texto(indice, opcional):
        if indice is None:
            return opcional
        return (
            _eh_int(indice)
            and 0 <= indice < len(constantes)
            and isinstance(constantes[indice], str)
        )

    for numero, bloco in enumerate(blocos):
        if bloco.tipo not in TIPOS_DE_BLOCO:
            raise _falha("tipo de bloco desconhecido", numero)
        if (bloco.tipo == TIPO_PRINCIPAL) != (numero == 0):
            raise _falha("o bloco principal deve ser o primeiro e unico", numero)
        if bloco.tipo == TIPO_FUNCAO:
            if not texto(bloco.nome, False) or not texto(bloco.retorno, True):
                raise _falha("cabecalho de funcao invalido", numero)
            if len(bloco.parametros) > MAX_PARAMETROS:
                raise _falha("parametros demais", numero)
            for parametro in bloco.parametros:
                if not texto(parametro.nome, False) or not texto(parametro.tipo, True):
                    raise _falha("parametro invalido", numero)
                padrao = parametro.padrao
                if padrao is not None and (
                    not _eh_int(padrao)
                    or not 0 <= padrao < len(blocos)
                    or blocos[padrao].tipo != TIPO_EXPRESSAO
                ):
                    raise _falha("valor padrao de parametro invalido", numero)
        elif bloco.nome is not None or bloco.retorno is not None or bloco.parametros:
            raise _falha("so bloco de funcao tem nome, retorno e parametros", numero)
        _conferir_instrucoes(programa, numero, bloco)
        _conferir_pilha(numero, bloco)
    return programa
