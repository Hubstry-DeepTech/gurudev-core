"""
GVM — Maquina Virtual de Pilha da linguagem GuruDev.

Executa modulos compilados (.gurub / ModuloGurub) utilizando quadros de chamada
proprios (sem recursao do Python para chamadas entre funcoes GuruDev).

Reaproveita diretamente as regras de valor, tipo, validacao de indice, limite de
recursao, ambiente e tabela de funcoes/metodos nativos de gurudev.interpreter,
gurudev.nativas e gurudev.instancia, sem duplica-las. Novas funcoes nativas
adicionadas em Builtins.registro() funcionam automaticamente sem alterar a GVM.
"""

from __future__ import annotations

import copy
import inspect
from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, List, Optional, Tuple

from ..compilador.ir import BlocoCodigo, ModuloGurub
from ..erros import GuruDevError
from ..gurumatrix import Coordenada5D
from ..instancia import EspacoDeClasse, FuncaoValor
from ..interpreter import (
    TIPOS_INTEROP_PADRAO,
    Ambiente,
    Interpreter,
    _descrever,
    _eh_numero,
    _erro_operador,
    _nome_tipo,
    _recusar_nome_interno,
)
from ..nativas import ArrayMethods, Builtins, ObjectMethods, StringMethods, _iguais


class _LinhaRef:
    """Adaptador minimo para reaproveitar helpers do interpretador que leem .lineno."""

    __slots__ = ("lineno",)

    def __init__(self, lineno: int) -> None:
        self.lineno = lineno


def _erro_bytecode(detalhe: str) -> GuruDevError:
    """Padroniza erros de invariante de bytecode sem expor texto interno do Python."""
    return GuruDevError(f"bytecode inválido: {detalhe}")


def _exigir_pilha(pilha: List[Any], minimo: int, contexto: str) -> None:
    if len(pilha) < minimo:
        raise _erro_bytecode(f"pilha insuficiente em {contexto}")


def _eh_sair_programa(exc: BaseException) -> bool:
    """Identifica excecao SairPrograma por nome de classe na hierarquia (MRO)."""
    return any(cls.__name__ == "SairPrograma" for cls in type(exc).__mro__)


def _codigo_sair_programa(exc: BaseException) -> int:
    bruto = getattr(exc, "codigo", 0)
    if bruto is None:
        return 0
    if isinstance(bruto, bool):
        return int(bruto)
    try:
        return int(bruto)
    except (TypeError, ValueError):
        return 1


def _limite_recursao_interpretador() -> int:
    """Le dinamicamente o limite de recursao de Interpreter, sem numero fixo."""
    return int(Interpreter.MAX_RECURSAO)


def _obter_nativas(argumentos: List[str]) -> Dict[str, Any]:
    """Consulta dinamicamente Builtins.registro() para incluir nativas novas."""
    sig = inspect.signature(Builtins.registro)
    if sig.parameters:
        for param in sig.parameters.values():
            if param.name in ("argumentos", "args", "argv"):
                return Builtins.registro(**{param.name: list(argumentos)})
    return Builtins.registro()


@dataclass
class _LigacaoPendente:
    """Estado de ligacao de parametros opcionais avaliados via quadros proprios."""

    bloco_fn: BlocoCodigo
    args: List[Any]
    amb_def: Ambiente
    call_env: Ambiente
    indice_param: int


@dataclass
class QuadroChamada:
    """Quadro proprio de chamada da GVM (sem usar a pilha de chamadas do Python)."""

    bloco: BlocoCodigo
    env: Ambiente
    pc: int = 0
    iteradores: List[Iterator[Any]] = field(default_factory=list)
    eh_funcao: bool = False
    eh_padrao: bool = False
    tipo_retorno: Optional[str] = None
    caso_chamada: Optional[str] = None
    nome_funcao: str = ""
    amb_def: Optional[Ambiente] = None
    profundidade_contada: bool = False
    ligacao_pendente: Optional[_LigacaoPendente] = None


@dataclass
class ResultadoExecucao:
    """Resultado completo de uma execucao na GVM."""

    codigo_saida: int
    env: Ambiente
    argumentos: List[str]
    encerrado_por_sair: bool = False
    instrucoes_executadas: int = 0
    call_log: List[str] = field(default_factory=list)
    recipients: Dict[str, Any] = field(default_factory=dict)
    contagem_coordenadas: Dict[Coordenada5D, int] = field(default_factory=dict)
    rastro: List[Tuple[int, int, str, int, int]] = field(default_factory=list)


class _MetaGVM(type):
    """Mantem GVM.MAX_RECURSAO sincronizado com Interpreter.MAX_RECURSAO."""

    @property
    def MAX_RECURSAO(cls) -> int:
        return _limite_recursao_interpretador()


class GVM(metaclass=_MetaGVM):
    """Maquina virtual de pilha da linguagem GuruDev."""

    def __init__(
        self,
        max_recursao: Optional[int] = None,
        argumentos: Optional[List[str]] = None,
        rastrear: bool = False,
        max_instrucoes: Optional[int] = None,
    ) -> None:
        self._max_recursao_explicito: Optional[int] = (
            None if max_recursao is None else int(max_recursao)
        )
        self.argumentos: List[str] = list(argumentos) if argumentos is not None else []
        self.rastrear = bool(rastrear)
        self.max_instrucoes = max_instrucoes
        self.tipos_interop = tuple(TIPOS_INTEROP_PADRAO)

        # Instancia leve do Interpreter apenas para reutilizar _verificar_tipo e
        # _validar_indice sem inicializar Alexandria nem copiar regras.
        self._regras = object.__new__(Interpreter)
        self._regras.env = Ambiente()

        # Estado de execucao
        self.env: Ambiente = Ambiente()
        self._modulo: Optional[ModuloGurub] = None
        self._pilha: List[Any] = []
        self._quadros: List[QuadroChamada] = []
        self._profundidade_chamada: int = 0
        self._nativas: Dict[str, Any] = {}
        self._constantes_nativas: Dict[str, Any] = {}
        self.call_log: List[str] = []
        self.recipients: Dict[str, Any] = {}
        self._instrucoes_executadas: int = 0
        self._contagem_coords: Dict[int, int] = {}
        self._rastro: List[Tuple[int, int, str, int, int]] = []

    @property
    def max_recursao(self) -> int:
        """Retorna o limite explicito ou le Interpreter.MAX_RECURSAO dinamicamente."""
        if self._max_recursao_explicito is not None:
            return self._max_recursao_explicito
        return _limite_recursao_interpretador()

    @max_recursao.setter
    def max_recursao(self, valor: Optional[int]) -> None:
        self._max_recursao_explicito = None if valor is None else int(valor)

    def _atualizar_regras_env(self, env: Ambiente) -> None:
        self._regras.env = env

    def _verificar_tipo(
        self,
        tipo: Optional[str],
        valor: Any,
        contexto: str,
        permitir_nulo: bool = True,
        ambiente: Optional[Ambiente] = None,
    ) -> None:
        self._atualizar_regras_env(ambiente or self.env)
        self._regras._verificar_tipo(
            tipo,
            valor,
            contexto,
            permitir_nulo=permitir_nulo,
            ambiente=ambiente or self.env,
        )

    def _validar_indice(self, alvo: Any, indice: Any, linha: int) -> None:
        self._regras._validar_indice(alvo, indice, _LinhaRef(linha))

    def _eh_super(self, nome: Optional[str], env: Ambiente) -> bool:
        return isinstance(nome, str) and nome == "super" and not env.has("super")

    def _recusar_imutavel(self, raiz: Optional[str], linha: int, env: Ambiente) -> None:
        if isinstance(raiz, str) and env.congelada(raiz):
            sufixo = f" (linha {linha})" if linha else ""
            raise GuruDevError(f"'{raiz}' e constante e nao pode mudar{sufixo}")

    def _aridade_bloco(self, bloco: BlocoCodigo) -> Tuple[int, int]:
        obrigatorios = sum(1 for p in bloco.parametros if p.padrao_bloco is None)
        return obrigatorios, len(bloco.parametros)

    def executar(
        self,
        modulo: ModuloGurub,
        argumentos: Optional[List[str]] = None,
    ) -> ResultadoExecucao:
        """Executa um ModuloGurub do inicio ao fim e devolve ResultadoExecucao."""
        if not modulo.blocos or modulo.blocos[0].tipo != "modulo":
            raise _erro_bytecode("modulo sem bloco principal valido")

        args_exec = list(self.argumentos) if argumentos is None else list(argumentos)
        self.argumentos = args_exec
        self._modulo = modulo
        self.env = Ambiente()
        self._pilha = []
        self._quadros = []
        self._profundidade_chamada = 0
        self.call_log = []
        self.recipients = {}
        self._instrucoes_executadas = 0
        self._contagem_coords = {}
        self._rastro = []

        self._nativas = _obter_nativas(args_exec)
        self._constantes_nativas = {
            nome: val for nome, val in self._nativas.items() if not callable(val)
        }

        quadro_inicial = QuadroChamada(
            bloco=modulo.blocos[0],
            env=self.env,
            pc=0,
            eh_funcao=False,
            nome_funcao="<modulo>",
        )
        self._quadros.append(quadro_inicial)

        codigo_saida = 0
        encerrado_por_sair = False
        try:
            self._executar_laco(nivel_parada=0)
        except BaseException as exc:
            if _eh_sair_programa(exc):
                codigo_saida = _codigo_sair_programa(exc)
                encerrado_por_sair = True
            elif isinstance(exc, GuruDevError):
                raise
            elif isinstance(exc, (KeyboardInterrupt, SystemExit)):
                raise
            else:
                raise _erro_bytecode("falha interna de execucao") from None

        contagem_final: Dict[Coordenada5D, int] = {}
        for cid, total in self._contagem_coords.items():
            if 0 <= cid < len(modulo.coordenadas):
                contagem_final[modulo.coordenadas[cid]] = total

        return ResultadoExecucao(
            codigo_saida=codigo_saida,
            env=self.env,
            argumentos=list(args_exec),
            encerrado_por_sair=encerrado_por_sair,
            instrucoes_executadas=self._instrucoes_executadas,
            call_log=list(self.call_log),
            recipients=dict(self.recipients),
            contagem_coordenadas=contagem_final,
            rastro=list(self._rastro),
        )

    # ============================================================
    # PREPARACAO DE QUADRO DE CHAMADA (SEM RECURSAO DO PYTHON)
    # ============================================================

    def _iniciar_chamada_funcao(
        self,
        fn: Any,
        args: List[Any],
        caso: Optional[str] = None,
    ) -> Optional[Tuple[bool, Any]]:
        """Inicia chamada a FuncaoValor.

        Se for nativa, executa e retorna (True, resultado).
        Se for funcao GuruDev, empilha quadro proprio e retorna None.
        """
        if not isinstance(fn, FuncaoValor):
            raise _erro_bytecode("alvo de chamada nao e uma funcao valida")

        if fn.nativa is not None:
            return True, self._chamar_nativa(fn.nativa, args)

        bloco_fn = fn.definicao
        if not isinstance(bloco_fn, BlocoCodigo):
            raise _erro_bytecode(f"definicao da funcao '{fn.nome}' invalida")

        if self._profundidade_chamada >= self.max_recursao:
            raise GuruDevError("profundidade maxima de recursao excedida")

        min_args, max_args = self._aridade_bloco(bloco_fn)
        if len(args) < min_args or len(args) > max_args:
            esperado = (
                f"{max_args}"
                if min_args == max_args
                else f"entre {min_args} e {max_args}"
            )
            raise GuruDevError(
                f"funcao '{bloco_fn.nome}' espera {esperado} argumento(s), "
                f"recebeu {len(args)}"
            )

        amb_def = fn.ambiente
        call_env = Ambiente() if caso == "INS" else Ambiente(pai=amb_def)
        quadro_fn = QuadroChamada(
            bloco=bloco_fn,
            env=call_env,
            pc=0,
            eh_funcao=True,
            tipo_retorno=bloco_fn.tipo_retorno,
            caso_chamada=caso,
            nome_funcao=bloco_fn.nome,
            amb_def=amb_def,
            profundidade_contada=True,
        )
        self._profundidade_chamada += 1
        self._quadros.append(quadro_fn)

        ligacao = _LigacaoPendente(
            bloco_fn=bloco_fn,
            args=args,
            amb_def=amb_def,
            call_env=call_env,
            indice_param=0,
        )
        try:
            self._avancar_ligacao_parametros(quadro_fn, ligacao)
        except BaseException:
            self._desempilhar_quadro_falha(quadro_fn)
            raise
        return None

    def _desempilhar_quadro_falha(self, quadro_alvo: QuadroChamada) -> None:
        while self._quadros:
            topo = self._quadros.pop()
            if topo.profundidade_contada:
                self._profundidade_chamada -= 1
            if topo is quadro_alvo:
                break
        if self._quadros:
            self.env = self._quadros[-1].env

    def _avancar_ligacao_parametros(
        self, quadro_fn: QuadroChamada, ligacao: _LigacaoPendente
    ) -> None:
        """Liga argumentos posicionais e empilha quadros para valores padrao."""
        assert self._modulo is not None
        params = ligacao.bloco_fn.parametros
        while ligacao.indice_param < len(params):
            idx = ligacao.indice_param
            p = params[idx]
            if idx < len(ligacao.args):
                val = ligacao.args[idx]
                self._verificar_tipo(
                    p.tipo,
                    val,
                    f"parametro '{p.nome}' de '{ligacao.bloco_fn.nome}'",
                    permitir_nulo=False,
                    ambiente=ligacao.amb_def,
                )
                ligacao.call_env.decl(p.nome, val, tipo=p.tipo)
                ligacao.indice_param += 1
            elif p.padrao_bloco is not None:
                if not (
                    isinstance(p.padrao_bloco, int)
                    and 0 <= p.padrao_bloco < len(self._modulo.blocos)
                ):
                    raise _erro_bytecode("bloco de valor padrao fora dos limites")
                quadro_fn.ligacao_pendente = ligacao
                bloco_padrao = self._modulo.blocos[p.padrao_bloco]
                quadro_pad = QuadroChamada(
                    bloco=bloco_padrao,
                    env=ligacao.amb_def,
                    pc=0,
                    eh_funcao=False,
                    eh_padrao=True,
                    nome_funcao=bloco_padrao.nome,
                    amb_def=ligacao.amb_def,
                )
                self._quadros.append(quadro_pad)
                return
            else:
                raise GuruDevError(
                    f"funcao '{ligacao.bloco_fn.nome}': "
                    f"parametro obrigatorio '{p.nome}' ausente"
                )
        quadro_fn.ligacao_pendente = None

    def _chamar_nativa(self, fn: Any, args: List[Any]) -> Any:
        try:
            return fn(*args)
        except BaseException as exc:
            if _eh_sair_programa(exc):
                raise
            if isinstance(exc, GuruDevError):
                raise
            if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                raise
            raise GuruDevError(f"erro em funcao nativa: {exc}") from exc

    def _como_chamavel(self, valor: Any) -> Any:
        """Entrega FuncaoValor como callable para metodos nativos (mapear/filtrar)."""
        if not isinstance(valor, FuncaoValor):
            return valor
        if valor.nativa is not None:
            return valor.nativa

        def chamar(*args: Any) -> Any:
            nivel_base = len(self._quadros)
            altura_pilha = len(self._pilha)
            try:
                res = self._iniciar_chamada_funcao(valor, list(args))
                if res is not None:
                    return res[1]
                self._executar_laco(nivel_parada=nivel_base)
                if len(self._pilha) <= altura_pilha:
                    raise _erro_bytecode("retorno ausente na pilha de callback")
                return self._pilha.pop()
            except BaseException as exc:
                while len(self._quadros) > nivel_base:
                    q = self._quadros.pop()
                    if q.profundidade_contada:
                        self._profundidade_chamada -= 1
                del self._pilha[altura_pilha:]
                if self._quadros:
                    self.env = self._quadros[-1].env
                if isinstance(exc, RecursionError):
                    raise GuruDevError("profundidade maxima de recursao excedida")
                raise

        return chamar

    # ============================================================
    # LACO PRINCIPAL DE EXECUCAO (PILHA + QUADROS PROPRIOS)
    # ============================================================

    def _executar_laco(self, nivel_parada: int) -> None:
        assert self._modulo is not None
        modulo = self._modulo
        constantes = modulo.constantes
        blocos = modulo.blocos
        pilha = self._pilha
        quadros = self._quadros
        rastrear = self.rastrear
        max_instr = self.max_instrucoes

        while len(quadros) > nivel_parada:
            quadro = quadros[-1]
            self.env = quadro.env
            instrs = quadro.bloco.instrucoes
            if not 0 <= quadro.pc < len(instrs):
                raise _erro_bytecode(
                    f"fim inesperado do bloco '{quadro.bloco.nome}' sem HALT/RETURN"
                )
            instr = instrs[quadro.pc]
            quadro.pc += 1

            self._instrucoes_executadas += 1
            if max_instr is not None and self._instrucoes_executadas > max_instr:
                raise GuruDevError("limite maximo de instrucoes excedido")

            if rastrear:
                cid = instr.coordenada_id
                self._contagem_coords[cid] = self._contagem_coords.get(cid, 0) + 1
                self._rastro.append(
                    (
                        quadro.bloco.id_bloco,
                        quadro.pc - 1,
                        instr.opcode,
                        instr.linha,
                        cid,
                    )
                )

            op = instr.opcode
            arg = instr.operando
            linha = instr.linha

            if op == "LOAD":
                if not (
                    isinstance(arg, int)
                    and not isinstance(arg, bool)
                    and 0 <= arg < len(constantes)
                ):
                    raise _erro_bytecode("indice de constante fora dos limites")
                pilha.append(constantes[arg])

            elif op == "POP":
                _exigir_pilha(pilha, 1, "POP")
                pilha.pop()

            elif op == "TO_BOOL":
                _exigir_pilha(pilha, 1, "TO_BOOL")
                pilha[-1] = bool(pilha[-1])

            elif op == "HALT":
                if quadro.eh_funcao or quadro.eh_padrao:
                    raise _erro_bytecode("HALT fora do bloco principal")
                quadros.pop()
                if quadros:
                    self.env = quadros[-1].env

            elif op == "ENTER_SCOPE":
                quadro.env = Ambiente(pai=quadro.env)
                self.env = quadro.env

            elif op == "EXIT_SCOPE":
                if quadro.env.pai is None:
                    raise _erro_bytecode("EXIT_SCOPE sem escopo aberto")
                quadro.env = quadro.env.pai
                self.env = quadro.env

            elif op == "DECL_VAR":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em DECL_VAR")
                if arg["tem_valor"]:
                    _exigir_pilha(pilha, 1, "DECL_VAR")
                    val = pilha.pop()
                else:
                    val = None
                permitir_nulo = (not arg["tem_valor"]) or bool(arg["literal_nulo"])
                self._verificar_tipo(
                    arg["tipo"],
                    val,
                    f"variavel '{arg['nome']}'",
                    permitir_nulo=permitir_nulo,
                    ambiente=quadro.env,
                )
                caso = arg["caso"]
                if caso == "ABL" and val is not None:
                    val = copy.deepcopy(val)
                quadro.env.decl(
                    arg["nome"],
                    val,
                    tipo=arg["tipo"] or None,
                    freeze=bool(arg["constante"]),
                )
                if caso == "DAT":
                    self.recipients[arg["nome"]] = val

            elif op == "STORE_VAR":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em STORE_VAR")
                _exigir_pilha(pilha, 1, "STORE_VAR")
                val = pilha.pop()
                nome = arg["nome"]
                caso = arg["caso"]
                if caso == "ABL" and val is not None:
                    val = copy.deepcopy(val)
                tipo_decl = quadro.env.tipo_de(nome)
                if tipo_decl:
                    self._verificar_tipo(
                        tipo_decl,
                        val,
                        f"variavel '{nome}'",
                        permitir_nulo=bool(arg["literal_nulo"]),
                        ambiente=quadro.env.ambiente_da_variavel(nome),
                    )
                if caso is not None:
                    if quadro.env.has(nome):
                        quadro.env.set(nome, val)
                    else:
                        quadro.env.decl(nome, val)
                    if caso == "DAT":
                        self.recipients[nome] = val
                else:
                    quadro.env.set(nome, val)

            elif op == "LOAD_VAR":
                pilha.append(quadro.env.get(arg))

            elif op == "LOAD_IDENT":
                pilha.append(self._carregar_identificador(arg, quadro.env))

            elif op == "DECL_FUNC":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em DECL_FUNC")
                bid = arg.get("bloco")
                if not (
                    isinstance(bid, int)
                    and not isinstance(bid, bool)
                    and 0 < bid < len(blocos)
                    and blocos[bid].tipo == "funcao"
                ):
                    raise _erro_bytecode("bloco de funcao invalido em DECL_FUNC")
                bloco_fn = blocos[bid]
                quadro.env.funcs[bloco_fn.nome] = bloco_fn
                if arg["caso"] == "VOC":
                    self.call_log.append(bloco_fn.nome)

            elif op == "BINARY_OP":
                _exigir_pilha(pilha, 2, "BINARY_OP")
                right = pilha.pop()
                left = pilha.pop()
                pilha.append(self._executar_binaria(arg, left, right, linha))

            elif op == "COMPARE":
                _exigir_pilha(pilha, 2, "COMPARE")
                right = pilha.pop()
                left = pilha.pop()
                pilha.append(self._executar_comparacao(arg, left, right, linha))

            elif op == "UNARY_OP":
                _exigir_pilha(pilha, 1, "UNARY_OP")
                val = pilha.pop()
                pilha.append(self._executar_unaria(arg, val, linha))

            elif op == "JUMP":
                if not (
                    isinstance(arg, int)
                    and not isinstance(arg, bool)
                    and 0 <= arg < len(instrs)
                ):
                    raise _erro_bytecode("destino de JUMP fora dos limites")
                quadro.pc = arg

            elif op == "JUMP_IF_FALSE":
                _exigir_pilha(pilha, 1, "JUMP_IF_FALSE")
                if not (
                    isinstance(arg, int)
                    and not isinstance(arg, bool)
                    and 0 <= arg < len(instrs)
                ):
                    raise _erro_bytecode("destino de JUMP_IF_FALSE fora dos limites")
                cond = pilha.pop()
                if not cond:
                    quadro.pc = arg

            elif op == "JUMP_IF_TRUE":
                _exigir_pilha(pilha, 1, "JUMP_IF_TRUE")
                if not (
                    isinstance(arg, int)
                    and not isinstance(arg, bool)
                    and 0 <= arg < len(instrs)
                ):
                    raise _erro_bytecode("destino de JUMP_IF_TRUE fora dos limites")
                cond = pilha.pop()
                if cond:
                    quadro.pc = arg

            elif op == "ITER_INIT":
                _exigir_pilha(pilha, 1, "ITER_INIT")
                iteravel = pilha.pop()
                if isinstance(iteravel, (list, str, dict)) and not isinstance(
                    iteravel, EspacoDeClasse
                ):
                    quadro.iteradores.append(iter(iteravel))
                else:
                    sufixo = f" (linha {linha})" if linha else ""
                    raise GuruDevError(f"{_nome_tipo(iteravel)} nao e iteravel{sufixo}")

            elif op == "ITER_NEXT":
                if not quadro.iteradores:
                    raise _erro_bytecode("ITER_NEXT sem iterador ativo")
                if not (
                    isinstance(arg, int)
                    and not isinstance(arg, bool)
                    and 0 <= arg < len(instrs)
                ):
                    raise _erro_bytecode("destino de ITER_NEXT fora dos limites")
                it = quadro.iteradores[-1]
                try:
                    item = next(it)
                    pilha.append(item)
                except StopIteration:
                    quadro.iteradores.pop()
                    quadro.pc = arg

            elif op == "ITER_POP":
                if not quadro.iteradores:
                    raise _erro_bytecode("ITER_POP sem iterador ativo")
                quadro.iteradores.pop()

            elif op == "FLOW_ERROR":
                raise GuruDevError(arg)

            elif op == "BUILD_ARRAY":
                if not (
                    isinstance(arg, int) and not isinstance(arg, bool) and arg >= 0
                ):
                    raise _erro_bytecode("quantidade invalida em BUILD_ARRAY")
                _exigir_pilha(pilha, arg, "BUILD_ARRAY")
                if arg:
                    elems = pilha[-arg:]
                    del pilha[-arg:]
                else:
                    elems = []
                pilha.append(elems)

            elif op == "BUILD_OBJECT":
                if not (
                    isinstance(arg, int) and not isinstance(arg, bool) and arg >= 0
                ):
                    raise _erro_bytecode("quantidade invalida em BUILD_OBJECT")
                _exigir_pilha(pilha, 2 * arg, "BUILD_OBJECT")
                objeto: Dict[str, Any] = {}
                if arg:
                    pares = pilha[-2 * arg :]
                    del pilha[-2 * arg :]
                    sufixo = f" (linha {linha})" if linha else ""
                    for i in range(0, len(pares), 2):
                        chave = pares[i]
                        valor = pares[i + 1]
                        if not isinstance(chave, str):
                            raise GuruDevError(
                                f"chave de objeto deve ser String, "
                                f"recebeu {_nome_tipo(chave)}{sufixo}"
                            )
                        objeto[chave] = valor
                pilha.append(objeto)

            elif op == "LOAD_INDEX":
                _exigir_pilha(pilha, 2, "LOAD_INDEX")
                indice = pilha.pop()
                alvo = pilha.pop()
                self._validar_indice(alvo, indice, linha)
                if isinstance(alvo, dict) and indice not in alvo:
                    sufixo = f" (linha {linha})" if linha else ""
                    raise GuruDevError(f"chave '{indice}' nao existe no objeto{sufixo}")
                pilha.append(alvo[indice])

            elif op == "CHECK_IMMUTABLE":
                self._recusar_imutavel(arg, linha, quadro.env)

            elif op == "CHECK_INDEX_WRITE":
                _exigir_pilha(pilha, 2, "CHECK_INDEX_WRITE")
                alvo = pilha[-2]
                indice = pilha[-1]
                self._validar_indice(alvo, indice, linha)
                if isinstance(alvo, str):
                    sufixo = f" (linha {linha})" if linha else ""
                    raise GuruDevError(
                        f"String nao pode ser alterada por indice{sufixo}"
                    )

            elif op == "STORE_INDEX":
                _exigir_pilha(pilha, 3, "STORE_INDEX")
                valor = pilha.pop()
                indice = pilha.pop()
                alvo = pilha.pop()
                if isinstance(alvo, list):
                    if not (
                        isinstance(indice, int)
                        and not isinstance(indice, bool)
                        and 0 <= indice < len(alvo)
                    ):
                        raise _erro_bytecode("indice invalido em STORE_INDEX")
                    alvo[indice] = valor
                elif isinstance(alvo, dict) and not isinstance(alvo, EspacoDeClasse):
                    if not isinstance(indice, str):
                        raise _erro_bytecode("chave invalida em STORE_INDEX")
                    alvo[indice] = valor
                else:
                    raise _erro_bytecode("alvo invalido em STORE_INDEX")

            elif op == "LOAD_PROP":
                _exigir_pilha(pilha, 1, "LOAD_PROP")
                _recusar_nome_interno(arg)
                obj = pilha.pop()
                pilha.append(self._ler_propriedade(obj, arg))

            elif op == "LOAD_PROP_VAR":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em LOAD_PROP_VAR")
                prop = arg["propriedade"]
                nome_obj = arg["objeto"]
                _recusar_nome_interno(prop)
                if self._eh_super(nome_obj, quadro.env):
                    raise GuruDevError(
                        f"'super' so chama metodos: use this.{prop} para o atributo"
                    )
                obj = quadro.env.get(nome_obj)
                pilha.append(self._ler_propriedade(obj, prop))

            elif op == "STORE_PROP":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em STORE_PROP")
                _exigir_pilha(pilha, 2, "STORE_PROP")
                val = pilha.pop()
                obj = pilha.pop()
                prop = arg["propriedade"]
                origem = arg["origem"]
                if isinstance(obj, EspacoDeClasse):
                    _recusar_nome_interno(prop)
                if isinstance(obj, dict) and not isinstance(obj, EspacoDeClasse):
                    obj[prop] = val
                else:
                    alvo_desc = (
                        _descrever(origem, obj)
                        if origem is not None
                        else _nome_tipo(obj)
                    )
                    raise GuruDevError(
                        f"nao e possivel atribuir '{prop}' em {alvo_desc}"
                    )

            elif op == "RESOLVE_CALLABLE":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em RESOLVE_CALLABLE")
                nome = arg["nome"]
                caso = arg["caso"]
                if caso == "VOC":
                    self.call_log.append(nome)
                fn = quadro.env.funcao_chamavel(nome)
                if fn is None:
                    nativa = self._nativas.get(nome)
                    if callable(nativa):
                        fn = FuncaoValor(nome, nativa=nativa)
                    else:
                        raise GuruDevError(f"funcao '{nome}' indefinida")
                pilha.append(fn)

            elif op == "CALL":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em CALL")
                argc = arg["argc"]
                if not (
                    isinstance(argc, int) and not isinstance(argc, bool) and argc >= 0
                ):
                    raise _erro_bytecode("argc invalido em CALL")
                _exigir_pilha(pilha, argc + 1, "CALL")
                caso = arg["caso"]
                if argc:
                    args = pilha[-argc:]
                    del pilha[-argc:]
                else:
                    args = []
                fn = pilha.pop()
                res = self._iniciar_chamada_funcao(fn, args, caso=caso)
                if res is not None:
                    pilha.append(res[1])

            elif op == "CHECK_METHOD_NAME":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em CHECK_METHOD_NAME")
                _recusar_nome_interno(arg["metodo"])
                if arg["eh_id_super"] and self._eh_super("super", quadro.env):
                    raise GuruDevError(
                        "'super' so vale em metodo de classe com 'extends'"
                    )

            elif op == "LOAD_METHOD_RECEIVER":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em LOAD_METHOD_RECEIVER")
                _recusar_nome_interno(arg["metodo"])
                if self._eh_super(arg["objeto"], quadro.env):
                    raise GuruDevError(
                        "'super' so vale em metodo de classe com 'extends'"
                    )
                pilha.append(quadro.env.get(arg["objeto"]))

            elif op == "CALL_METHOD":
                if not isinstance(arg, dict):
                    raise _erro_bytecode("operando invalido em CALL_METHOD")
                argc = arg["argc"]
                if not (
                    isinstance(argc, int) and not isinstance(argc, bool) and argc >= 0
                ):
                    raise _erro_bytecode("argc invalido em CALL_METHOD")
                _exigir_pilha(pilha, argc + 1, "CALL_METHOD")
                if argc:
                    args = pilha[-argc:]
                    del pilha[-argc:]
                else:
                    args = []
                obj = pilha.pop()
                res = self._despachar_metodo(
                    obj=obj,
                    metodo=arg["metodo"],
                    args=args,
                    raiz=arg["raiz"],
                    origem=arg["origem"],
                    linha=linha,
                    env=quadro.env,
                )
                if res is not None:
                    pilha.append(res[1])

            elif op == "RETURN":
                _exigir_pilha(pilha, 1, "RETURN")
                valor_ret = pilha.pop()
                self._processar_retorno(quadro, valor_ret)

            else:
                raise _erro_bytecode(f"opcode desconhecido '{op}'")

    def _processar_retorno(self, quadro: QuadroChamada, valor_ret: Any) -> None:
        if quadro.eh_padrao:
            self._quadros.pop()
            if not self._quadros or self._quadros[-1].ligacao_pendente is None:
                raise _erro_bytecode("retorno de valor padrao sem quadro chamador")
            chamador = self._quadros[-1]
            lig = chamador.ligacao_pendente
            assert lig is not None
            p = lig.bloco_fn.parametros[lig.indice_param]
            try:
                self._verificar_tipo(
                    p.tipo,
                    valor_ret,
                    f"parametro '{p.nome}' de '{lig.bloco_fn.nome}'",
                    permitir_nulo=False,
                    ambiente=lig.amb_def,
                )
                lig.call_env.decl(p.nome, valor_ret, tipo=p.tipo)
                lig.indice_param += 1
                self._avancar_ligacao_parametros(chamador, lig)
            except BaseException:
                self._desempilhar_quadro_falha(chamador)
                raise
            return

        if not quadro.eh_funcao:
            raise GuruDevError("return fora de funcao")

        self._quadros.pop()
        if quadro.profundidade_contada:
            self._profundidade_chamada -= 1
        if self._quadros:
            self.env = self._quadros[-1].env

        tipo_ret = quadro.tipo_retorno
        if tipo_ret:
            self._verificar_tipo(
                tipo_ret,
                valor_ret,
                f"retorno de '{quadro.nome_funcao}'",
                permitir_nulo=(tipo_ret in ("Void", "Object")),
                ambiente=quadro.amb_def,
            )
        if quadro.caso_chamada == "ABL":
            valor_ret = copy.deepcopy(valor_ret)
        self._pilha.append(valor_ret)

    # ============================================================
    # AUXILIARES DE SEMANTICA (REAPROVEITANDO INTERPRETADOR/NATIVAS)
    # ============================================================

    def _carregar_identificador(self, nome: str, env: Ambiente) -> Any:
        if env.has(nome) or env.get_func(nome):
            return env.valor_ou_funcao(nome)
        if nome in self._constantes_nativas:
            return self._constantes_nativas[nome]
        if nome in self._nativas:
            return FuncaoValor(nome, nativa=self._nativas[nome])
        return env.get(nome)

    def _ler_propriedade(self, obj: Any, prop: str) -> Any:
        if isinstance(obj, dict) and not isinstance(obj, EspacoDeClasse):
            return obj.get(prop)
        if self.tipos_interop and isinstance(obj, self.tipos_interop):
            return getattr(obj, prop, None)
        return None

    def _despachar_metodo(
        self,
        obj: Any,
        metodo: str,
        args: List[Any],
        raiz: Optional[str],
        origem: Optional[str],
        linha: int,
        env: Ambiente,
    ) -> Optional[Tuple[bool, Any]]:
        if isinstance(obj, dict) and not isinstance(obj, EspacoDeClasse):
            membro = obj.get(metodo)
            if isinstance(membro, FuncaoValor):
                return self._iniciar_chamada_funcao(membro, args)
            if callable(membro):
                return True, self._chamar_nativa(membro, args)
            if metodo in ObjectMethods._METHODS:
                if metodo in ObjectMethods.MUTADORES:
                    self._recusar_imutavel(raiz, linha, env)
                return True, self._chamar_nativa(
                    ObjectMethods.dispatch, [obj, metodo, args]
                )
        elif isinstance(obj, str) and metodo in StringMethods._METHODS:
            return True, self._chamar_nativa(
                StringMethods.dispatch, [obj, metodo, args]
            )
        elif isinstance(obj, list) and metodo in ArrayMethods._METHODS:
            if metodo in ArrayMethods.MUTADORES:
                self._recusar_imutavel(raiz, linha, env)
            if metodo in ArrayMethods.COM_FUNCAO:
                args = [self._como_chamavel(a) for a in args]
            return True, self._chamar_nativa(ArrayMethods.dispatch, [obj, metodo, args])
        elif self.tipos_interop and isinstance(obj, self.tipos_interop):
            method = getattr(obj, metodo, None)
            if callable(method):
                return True, self._chamar_nativa(method, args)

        desc = _descrever(origem, obj) if origem is not None else _nome_tipo(obj)
        raise GuruDevError(f"metodo '{metodo}' nao encontrado em {desc}")

    def _executar_binaria(self, op: str, left: Any, right: Any, linha: int) -> Any:
        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return Builtins._repr(left) + Builtins._repr(right)
            if _eh_numero(left) and _eh_numero(right):
                return left + right
            if isinstance(left, list) and isinstance(right, list):
                return list(left) + list(right)
            raise _erro_operador(op, left, right, lineno=linha)

        if not (_eh_numero(left) and _eh_numero(right)):
            raise _erro_operador(op, left, right, lineno=linha)
        try:
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if right == 0:
                sufixo = f" (linha {linha})" if linha else ""
                raise GuruDevError(f"divisao por zero{sufixo}")
            if op == "/":
                return left / right
            if op == "%":
                return left % right
        except (OverflowError, MemoryError) as exc:
            sufixo = f" (linha {linha})" if linha else ""
            raise GuruDevError(f"estouro aritmetico{sufixo}") from exc
        raise _erro_bytecode(f"operador binario desconhecido '{op}'")

    def _executar_comparacao(self, op: str, left: Any, right: Any, linha: int) -> bool:
        if op == "==":
            return _iguais(left, right)
        if op == "!=":
            return not _iguais(left, right)
        mesmos_tipos = (_eh_numero(left) and _eh_numero(right)) or (
            isinstance(left, str) and isinstance(right, str)
        )
        if not mesmos_tipos:
            raise _erro_operador(op, left, right, lineno=linha)
        if op == "<":
            return bool(left < right)
        if op == ">":
            return bool(left > right)
        if op == "<=":
            return bool(left <= right)
        if op == ">=":
            return bool(left >= right)
        raise _erro_bytecode(f"operador de comparacao desconhecido '{op}'")

    def _executar_unaria(self, op: str, val: Any, linha: int) -> Any:
        if op == "-":
            if not _eh_numero(val):
                raise _erro_operador("-", val, lineno=linha)
            return -val
        if op == "!":
            return not val
        raise _erro_bytecode(f"operador unario desconhecido '{op}'")
