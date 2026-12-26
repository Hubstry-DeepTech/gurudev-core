"""
GuruDev — GVM v0.1, a maquina virtual que executa a IR (arquivos .gurub).

Maquina de pilha com quadros proprios: uma chamada de funcao GuruDev nao
ocupa a pilha do Python. Os valores, as funcoes nativas, os ambientes e as
regras de operadores e de tipos sao os mesmos do interpretador, que e o
gabarito de comportamento: mesma saida, mesmas mensagens de erro, mesmo
codigo de saida.

O que a GVM v0.1 nao executa (classes, importar, compensacao, paralelo,
subescritas) e recusado pelo compilador; aqui nao ha opcode para isso.

A coordenada da GuruMatrix chega como instrucao TAG. A GVM so conta as
visitas a cada coordenada (rastro); a coordenada nunca muda o resultado.

Seguranca: a GVM executa apenas programas ja conferidos por `ir.verificar`.
Nenhum nome vindo do programa e usado para buscar atributo do Python; os
metodos chamaveis sao os das tabelas da linguagem. Qualquer falha interna
vira GuruDevError.
"""

import copy
import os

from . import ir
from . import operadores as _op
from .erros import GuruDevError, SaidaPrograma
from .instancia import FuncaoValor
from .interpreter import CONSTANTES, NATIVAS, Ambiente
from .nativas import ArrayMethods, ObjectMethods, StringMethods
from .sistema import Sistema

_RECURSAO = "profundidade maxima de recursao excedida"

# Numero de cada opcode: o laco principal compara inteiros.
_NUM = {nome: numero for numero, nome in enumerate(sorted(ir.OPCODES))}
_ADD = _NUM["ADD"]
_AND_JUMP = _NUM["AND_JUMP"]
_BUILD_LIST = _NUM["BUILD_LIST"]
_CALL = _NUM["CALL"]
_CALL_METHOD = _NUM["CALL_METHOD"]
_CHECK_CONST = _NUM["CHECK_CONST"]
_CHECK_INDEX = _NUM["CHECK_INDEX"]
_CHECK_KEY = _NUM["CHECK_KEY"]
_DECLARE = _NUM["DECLARE"]
_DEFINE = _NUM["DEFINE"]
_DIV = _NUM["DIV"]
_EQ = _NUM["EQ"]
_FOR_NEXT = _NUM["FOR_NEXT"]
_GE = _NUM["GE"]
_GET_INDEX = _NUM["GET_INDEX"]
_GET_PROP = _NUM["GET_PROP"]
_GT = _NUM["GT"]
_HALT = _NUM["HALT"]
_ITER = _NUM["ITER"]
_JUMP = _NUM["JUMP"]
_JUMP_IF_FALSE = _NUM["JUMP_IF_FALSE"]
_LE = _NUM["LE"]
_LOAD = _NUM["LOAD"]
_LOAD_NAME = _NUM["LOAD_NAME"]
_LOAD_VAR = _NUM["LOAD_VAR"]
_LT = _NUM["LT"]
_MOD = _NUM["MOD"]
_MUL = _NUM["MUL"]
_NE = _NUM["NE"]
_NEG = _NUM["NEG"]
_NEW_OBJECT = _NUM["NEW_OBJECT"]
_NOT = _NUM["NOT"]
_OR_JUMP = _NUM["OR_JUMP"]
_POP = _NUM["POP"]
_POP_SCOPE = _NUM["POP_SCOPE"]
_PUSH_SCOPE = _NUM["PUSH_SCOPE"]
_RAISE = _NUM["RAISE"]
_RESOLVE = _NUM["RESOLVE"]
_RETURN = _NUM["RETURN"]
_SET_ENTRY = _NUM["SET_ENTRY"]
_SET_INDEX = _NUM["SET_INDEX"]
_SET_PROP = _NUM["SET_PROP"]
_STORE = _NUM["STORE"]
_SUB = _NUM["SUB"]
_TAG = _NUM["TAG"]
_TO_BOOL = _NUM["TO_BOOL"]
_SIMBOLO = {_NUM[nome]: simbolo for nome, simbolo in ir.BINARIOS.items()}


class _Parametro:
    __slots__ = ("nome", "tipo", "padrao")

    def __init__(self, nome, tipo, padrao):
        self.nome = nome
        self.tipo = tipo
        self.padrao = padrao  # _Bloco de expressao, ou None


class _Bloco:
    """Bloco pronto para execucao: operandos ja resolvidos."""

    __slots__ = (
        "tipo",
        "nome",
        "retorno",
        "parametros",
        "min_args",
        "codigo",
        "linhas",
        "linhas_proprias",
    )

    def __init__(self):
        self.tipo = ir.TIPO_PRINCIPAL
        self.nome = None
        self.retorno = None
        self.parametros = ()
        self.min_args = 0
        self.codigo = ()
        self.linhas = ()  # linha que localiza o erro (propria ou herdada)
        self.linhas_proprias = ()  # linha do proprio no; 0 se herdada


class _Quadro:
    __slots__ = ("bloco", "codigo", "pc", "pilha", "env", "caso", "conta")

    def __init__(self, bloco, env, caso=None, conta=False):
        self.bloco = bloco
        self.codigo = bloco.codigo
        self.pc = 0
        self.pilha = []
        self.env = env
        self.caso = caso
        self.conta = conta  # True para chamada de funcao (conta na recursao)


class _Iterador:
    """Iterador de um para-cada; nunca e um valor do programa."""

    __slots__ = ("it",)

    def __init__(self, valor):
        self.it = iter(valor)


def preparar(programa):
    """ProgramaIR verificado -> lista de _Bloco com operandos resolvidos."""
    ir.verificar(programa)
    constantes = programa.constantes
    blocos = [_Bloco() for _ in programa.blocos]
    for bloco, origem in zip(blocos, programa.blocos):
        bloco.tipo = origem.tipo
        if origem.tipo == ir.TIPO_FUNCAO:
            bloco.nome = constantes[origem.nome]
            if origem.retorno is not None:
                bloco.retorno = constantes[origem.retorno]
            bloco.parametros = tuple(
                _Parametro(
                    constantes[p.nome],
                    None if p.tipo is None else constantes[p.tipo],
                    None if p.padrao is None else blocos[p.padrao],
                )
                for p in origem.parametros
            )
            bloco.min_args = sum(1 for p in bloco.parametros if p.padrao is None)
        codigo = []
        for instr in origem.instrucoes:
            args = []
            for tipo, valor in zip(ir.OPCODES[instr.op], instr.args):
                if tipo in ("K", "S", "S?"):
                    args.append(None if valor is None else constantes[valor])
                elif tipo == "B":
                    args.append(blocos[valor])
                else:
                    args.append(valor)
            codigo.append((_NUM[instr.op], *args))
        bloco.codigo = tuple(codigo)
        bloco.linhas = tuple(i.linha for i in origem.instrucoes)
        bloco.linhas_proprias = tuple(
            0 if i.herdada else i.linha for i in origem.instrucoes
        )
    return blocos


class GVM:
    """Maquina virtual GuruDev v0.1.

    Sem `permissoes`, o programa nao le nem grava arquivos (uso embutido),
    como no interpretador.
    """

    MAX_RECURSAO = 100

    def __init__(
        self, max_recursao=None, permissoes=None, argumentos=None, max_passos=None
    ):
        self.sistema = Sistema(permissoes, argumentos)
        # Orcamento opcional de saltos e chamadas, para quem executa .gurub de
        # terceiros: todo laco sem fim passa por um salto ou por uma chamada.
        self.max_passos = None if max_passos is None else int(max_passos)
        self.passos = 0
        self.nativas = dict(NATIVAS)
        self.nativas.update(self.sistema.nativas())
        self.max_recursao = (
            self.MAX_RECURSAO if max_recursao is None else int(max_recursao)
        )
        self.env = Ambiente()
        self.codigo_saida = None
        self.call_log = []
        self.recipients = {}
        self.visitas = {}  # indice da coordenada -> vezes em que o bloco rodou
        self.programa = None
        self.arquivo = None
        self.quadros = []
        self.profundidade = 0

    # ------------------------------------------------------------ entrada

    def executar(self, programa):
        """Executa um ProgramaIR. `codigo_saida` guarda o valor de sair()."""
        blocos = preparar(programa)
        self.programa = programa
        self.arquivo = programa.fonte or None
        self.env.arquivo = self.arquivo
        self.quadros = [_Quadro(blocos[0], self.env)]
        self.profundidade = 0
        try:
            self._laco(0)
        except SaidaPrograma as saida:
            self.codigo_saida = saida.codigo
        except RecursionError:
            raise GuruDevError(_RECURSAO) from None
        return self

    def rastro(self):
        """[(numero da coordenada, texto GuruMatrix[..], linha, visitas)]."""
        if self.programa is None:
            return []
        return [
            (indice + 1, coord.texto(), coord.linha, self.visitas.get(indice, 0))
            for indice, coord in enumerate(self.programa.coordenadas)
        ]

    # ------------------------------------------------------------ chamadas

    def _preparar_chamada(self, fn, args, caso):
        """Confere recursao, aridade e tipos; devolve o quadro da funcao."""
        if self.profundidade >= self.max_recursao:
            raise GuruDevError(_RECURSAO)
        bloco = fn.definicao
        if not isinstance(bloco, _Bloco) or bloco.tipo != ir.TIPO_FUNCAO:
            raise GuruDevError("programa compilado invalido: chamada sem funcao")
        amb_def = fn.ambiente
        call_env = Ambiente() if caso == "INS" else Ambiente(pai=amb_def)
        params = bloco.parametros
        recebidos = len(args)
        min_args, max_args = bloco.min_args, len(params)
        if recebidos < min_args or recebidos > max_args:
            if min_args == max_args:
                esperado = f"{max_args}"
            else:
                esperado = f"entre {min_args} e {max_args}"
            raise GuruDevError(
                f"funcao '{bloco.nome}' espera {esperado} argumento(s), "
                f"recebeu {recebidos}"
            )
        for i, p in enumerate(params):
            if i < recebidos:
                val = args[i]
            elif p.padrao is not None:
                val = self._avaliar(p.padrao, amb_def)
            else:
                raise GuruDevError(
                    f"funcao '{bloco.nome}': parametro obrigatorio '{p.nome}' ausente"
                )
            if p.tipo:
                _op.verificar_tipo(
                    p.tipo, val, f"parametro '{p.nome}' de '{bloco.nome}'", False
                )
            call_env.decl(p.nome, val, tipo=p.tipo)
        return _Quadro(bloco, call_env, caso, True)

    def _avaliar(self, bloco, ambiente):
        """Valor de um bloco de expressao (valor padrao de parametro)."""
        base = len(self.quadros)
        self.quadros.append(_Quadro(bloco, ambiente))
        return self._laco(base)

    def _invocar(self, fn, args):
        """Chama uma FuncaoValor a pedido de uma funcao nativa (mapear...)."""
        if fn.nativa is not None:
            return fn.nativa(*args)
        base = len(self.quadros)
        quadro = self._preparar_chamada(fn, args, None)
        self.quadros.append(quadro)
        self.profundidade += 1
        return self._laco(base)

    def _como_chamavel(self, valor):
        if not isinstance(valor, FuncaoValor):
            return valor

        def chamar(*args):
            try:
                return self._invocar(valor, list(args))
            except RecursionError:
                raise GuruDevError(_RECURSAO)

        return chamar

    def _localizar(self, erro):
        """Linha do erro: a instrucao mais interna que tenha linha."""
        if erro.linha is not None:
            return
        for quadro in reversed(self.quadros):
            posicao = quadro.pc - 1
            linhas = quadro.bloco.linhas
            if 0 <= posicao < len(linhas) and linhas[posicao]:
                erro.linha = linhas[posicao]
                erro.arquivo = self.arquivo
                return

    # ------------------------------------------------------------ laco

    def _laco(self, base):
        """Executa ate o quadro de indice `base` retornar; devolve o valor."""
        quadros = self.quadros
        q = quadros[-1]
        codigo = q.codigo
        pilha = q.pilha
        env = q.env
        pc = q.pc
        nativas = self.nativas
        limitar = self.max_passos is not None
        try:
            while True:
                ins = codigo[pc]
                pc += 1
                op = ins[0]
                if limitar and (
                    op == _JUMP or op == _FOR_NEXT or op == _CALL or op == _CALL_METHOD
                ):
                    self.passos += 1
                    if self.passos > self.max_passos:
                        raise GuruDevError(
                            f"limite de {self.max_passos} passos da maquina "
                            "virtual excedido"
                        )
                if op == _LOAD:
                    pilha.append(ins[1])
                elif op == _LOAD_NAME:
                    nome = ins[1]
                    if env.has(nome) or env.get_func(nome):
                        pilha.append(env.valor_ou_funcao(nome))
                    elif nome in CONSTANTES:
                        pilha.append(CONSTANTES[nome])
                    elif nome in nativas:
                        pilha.append(FuncaoValor(nome, nativa=nativas[nome]))
                    else:
                        pilha.append(env.get(nome))
                elif op in _SIMBOLO:
                    direita = pilha.pop()
                    esquerda = pilha.pop()
                    pilha.append(
                        _op.binario(
                            _SIMBOLO[op],
                            esquerda,
                            direita,
                            q.bloco.linhas_proprias[pc - 1],
                        )
                    )
                elif op == _JUMP_IF_FALSE:
                    if not pilha.pop():
                        pc = ins[1]
                elif op == _JUMP:
                    pc = ins[1]
                elif op == _STORE:
                    val = pilha.pop()
                    nome, nulo_literal, caso = ins[1], ins[2], ins[3]
                    if caso == "ABL" and val is not None:
                        val = copy.deepcopy(val)
                    tipo_decl = env.tipo_de(nome)
                    if tipo_decl:
                        _op.verificar_tipo(
                            tipo_decl, val, f"variavel '{nome}'", bool(nulo_literal)
                        )
                    if caso is not None:
                        if env.has(nome):
                            env.set(nome, val)
                        else:
                            env.decl(nome, val)
                        if caso == "DAT":
                            self.recipients[nome] = val
                    else:
                        env.set(nome, val)
                elif op == _DECLARE:
                    val = pilha.pop()
                    nome, tipo, marcas, caso = ins[1], ins[2], ins[3], ins[4]
                    if tipo:
                        _op.verificar_tipo(
                            tipo, val, f"variavel '{nome}'", bool(marcas & 1)
                        )
                    if caso == "ABL" and val is not None:
                        val = copy.deepcopy(val)
                    env.decl(nome, val, tipo=tipo, freeze=bool(marcas & 2))
                    if caso == "DAT":
                        self.recipients[nome] = val
                elif op == _LOAD_VAR:
                    pilha.append(env.get(ins[1]))
                elif op == _POP:
                    pilha.pop()
                elif op == _PUSH_SCOPE:
                    env = Ambiente(pai=env)
                elif op == _POP_SCOPE:
                    env = env.pai
                elif op == _RESOLVE:
                    nome = ins[1]
                    if ins[2]:
                        self.call_log.append(nome)
                    fn = env.funcao_chamavel(nome)
                    if fn is None:
                        nativa = nativas.get(nome)
                        if not callable(nativa):
                            raise GuruDevError(f"funcao '{nome}' indefinida")
                        fn = FuncaoValor(nome, nativa=nativa)
                    pilha.append(fn)
                elif op == _CALL or op == _CALL_METHOD:
                    q.pc = pc
                    q.env = env
                    if op == _CALL:
                        quantidade, caso = ins[1], ins[2]
                        if quantidade:
                            args = pilha[-quantidade:]
                            del pilha[-quantidade:]
                        else:
                            args = []
                        fn = pilha.pop()
                        if not isinstance(fn, FuncaoValor):
                            raise GuruDevError(
                                "programa compilado invalido: CALL sem funcao"
                            )
                    else:
                        metodo, quantidade = ins[1], ins[2]
                        if quantidade:
                            args = pilha[-quantidade:]
                            del pilha[-quantidade:]
                        else:
                            args = []
                        obj = pilha.pop()
                        fn = self._metodo(obj, metodo, args, ins, env, q, pc)
                        if fn is None:
                            # metodo nativo: o resultado ja esta em args[0]
                            pilha.append(args[0])
                            continue
                        caso = None
                    if fn.nativa is not None:
                        pilha.append(fn.nativa(*args))
                        continue
                    novo = self._preparar_chamada(fn, args, caso)
                    quadros.append(novo)
                    self.profundidade += 1
                    q = novo
                    codigo = q.codigo
                    pilha = q.pilha
                    env = q.env
                    pc = 0
                elif op == _RETURN:
                    valor = pilha.pop()
                    feito = quadros.pop()
                    if feito.conta:
                        self.profundidade -= 1
                    q = quadros[-1]
                    codigo = q.codigo
                    pilha = q.pilha
                    env = q.env
                    pc = q.pc
                    bloco = feito.bloco
                    if bloco.tipo == ir.TIPO_FUNCAO:
                        retorno = bloco.retorno
                        if retorno:
                            _op.verificar_tipo(
                                retorno,
                                valor,
                                f"retorno de '{bloco.nome}'",
                                retorno in ("Void", "Object"),
                            )
                        if feito.caso == "ABL":
                            valor = copy.deepcopy(valor)
                    if len(quadros) == base:
                        return valor
                    pilha.append(valor)
                elif op == _GET_INDEX:
                    indice = pilha.pop()
                    alvo = pilha.pop()
                    pilha.append(
                        _op.obter_indice(alvo, indice, q.bloco.linhas_proprias[pc - 1])
                    )
                elif op == _GET_PROP:
                    obj = pilha.pop()
                    pilha.append(obj.get(ins[1]) if isinstance(obj, dict) else None)
                elif op == _BUILD_LIST:
                    quantidade = ins[1]
                    if quantidade:
                        itens = pilha[-quantidade:]
                        del pilha[-quantidade:]
                    else:
                        itens = []
                    pilha.append(itens)
                elif op == _FOR_NEXT:
                    iterador = pilha[-1]
                    if not isinstance(iterador, _Iterador):
                        raise GuruDevError(
                            "programa compilado invalido: FOR_NEXT sem ITER"
                        )
                    try:
                        pilha.append(next(iterador.it))
                    except StopIteration:
                        pilha.pop()
                        pc = ins[1]
                    except RuntimeError:
                        linha = q.bloco.linhas_proprias[pc - 1]
                        raise GuruDevError(
                            "para: o Object mudou de tamanho durante o percurso"
                            f"{_op.sufixo_linha(linha)}"
                        ) from None
                elif op == _ITER:
                    iteravel = pilha.pop()
                    if not isinstance(iteravel, (list, str, dict)):
                        linha = q.bloco.linhas_proprias[pc - 1]
                        raise GuruDevError(
                            f"para: {_op.nome_tipo(iteravel)} nao pode ser "
                            "percorrido; use Array, String ou Object"
                            f"{_op.sufixo_linha(linha)}"
                        )
                    pilha.append(_Iterador(iteravel))
                elif op == _AND_JUMP:
                    if not pilha.pop():
                        pilha.append(False)
                        pc = ins[1]
                elif op == _OR_JUMP:
                    if pilha.pop():
                        pilha.append(True)
                        pc = ins[1]
                elif op == _TO_BOOL:
                    pilha.append(bool(pilha.pop()))
                elif op == _NOT:
                    pilha.append(not pilha.pop())
                elif op == _NEG:
                    pilha.append(
                        _op.unario("-", pilha.pop(), q.bloco.linhas_proprias[pc - 1])
                    )
                elif op == _DEFINE:
                    bloco = ins[1]
                    env.funcs[bloco.nome] = bloco
                    if ins[2]:
                        self.call_log.append(bloco.nome)
                elif op == _NEW_OBJECT:
                    pilha.append({})
                elif op == _CHECK_KEY:
                    chave = pilha[-1]
                    if not isinstance(chave, str):
                        linha = q.bloco.linhas_proprias[pc - 1]
                        raise GuruDevError(
                            "chave de objeto deve ser String, recebeu "
                            f"{_op.nome_tipo(chave)}{_op.sufixo_linha(linha)}"
                        )
                elif op == _SET_ENTRY:
                    val = pilha.pop()
                    chave = pilha.pop()
                    objeto = pilha[-1]
                    if not isinstance(objeto, dict) or not isinstance(chave, str):
                        raise GuruDevError(
                            "programa compilado invalido: SET_ENTRY fora de objeto"
                        )
                    objeto[chave] = val
                elif op == _CHECK_INDEX:
                    linha = q.bloco.linhas_proprias[pc - 1]
                    _op.validar_indice(pilha[-2], pilha[-1], linha)
                    _op.recusar_texto_por_indice(pilha[-2], linha)
                elif op == _SET_INDEX:
                    val = pilha.pop()
                    indice = pilha.pop()
                    alvo = pilha.pop()
                    _op.atribuir_indice(
                        alvo, indice, val, q.bloco.linhas_proprias[pc - 1]
                    )
                elif op == _SET_PROP:
                    val = pilha.pop()
                    obj = pilha.pop()
                    if not isinstance(obj, dict):
                        origem = ins[2]
                        descricao = (
                            f"'{origem}'" if origem is not None else _op.nome_tipo(obj)
                        )
                        raise GuruDevError(
                            f"nao e possivel atribuir '{ins[1]}' em {descricao}"
                        )
                    obj[ins[1]] = val
                elif op == _CHECK_CONST:
                    if env.congelada(ins[1]):
                        linha = q.bloco.linhas_proprias[pc - 1]
                        raise GuruDevError(
                            f"'{ins[1]}' e constante e nao pode mudar"
                            f"{_op.sufixo_linha(linha)}"
                        )
                elif op == _TAG:
                    self.visitas[ins[1]] = self.visitas.get(ins[1], 0) + 1
                elif op == _RAISE:
                    raise GuruDevError(ins[1])
                elif op == _HALT:
                    q.pc = pc
                    return None
                else:
                    raise GuruDevError("programa compilado invalido: opcode sem acao")
        except GuruDevError as erro:
            q.pc = pc
            self._localizar(erro)
            raise
        except (SaidaPrograma, RecursionError, KeyboardInterrupt, BrokenPipeError):
            raise
        except Exception as falha:
            q.pc = pc
            erro = GuruDevError(
                f"falha interna da maquina virtual ({type(falha).__name__})"
            )
            self._localizar(erro)
            raise erro from None

    def _metodo(self, obj, metodo, args, ins, env, q, pc):
        """Resolve obj.metodo(args).

        Devolve a FuncaoValor a chamar, ou None quando o metodo e nativo; nesse
        caso o resultado fica em args[0].
        """
        origem, raiz = ins[3], ins[4]
        if isinstance(obj, dict):
            guardada = obj.get(metodo)
            if isinstance(guardada, FuncaoValor):
                return guardada
            if metodo in ObjectMethods._METHODS:
                if metodo in ObjectMethods.MUTADORES:
                    self._recusar_imutavel(raiz, env, q, pc)
                args[:] = [ObjectMethods.dispatch(obj, metodo, args)]
                return None
        elif isinstance(obj, str) and metodo in StringMethods._METHODS:
            args[:] = [StringMethods.dispatch(obj, metodo, args)]
            return None
        elif isinstance(obj, list) and metodo in ArrayMethods._METHODS:
            if metodo in ArrayMethods.MUTADORES:
                self._recusar_imutavel(raiz, env, q, pc)
            if metodo in ArrayMethods.COM_FUNCAO:
                chamaveis = [self._como_chamavel(a) for a in args]
                args[:] = [ArrayMethods.dispatch(obj, metodo, chamaveis)]
                return None
            args[:] = [ArrayMethods.dispatch(obj, metodo, args)]
            return None
        descricao = f"'{origem}'" if origem is not None else _op.nome_tipo(obj)
        raise GuruDevError(f"metodo '{metodo}' nao encontrado em {descricao}")

    @staticmethod
    def _recusar_imutavel(raiz, env, q, pc):
        if raiz is not None and env.congelada(raiz):
            linha = q.bloco.linhas_proprias[pc - 1]
            raise GuruDevError(
                f"'{raiz}' e constante e nao pode mudar{_op.sufixo_linha(linha)}"
            )


# ------------------------------------------------------------------ atalhos


def executar_programa(
    programa, permissoes=None, argumentos=None, max_recursao=None, max_passos=None
):
    """Executa um ProgramaIR numa GVM nova e a devolve."""
    return GVM(max_recursao, permissoes, argumentos, max_passos).executar(programa)


def executar_arquivo(
    caminho, permissoes=None, argumentos=None, max_recursao=None, max_passos=None
):
    """Carrega (validando) e executa um arquivo .gurub."""
    from .gurub import carregar

    if not os.path.isfile(caminho):
        raise GuruDevError(f"executar: arquivo nao encontrado: '{caminho}'")
    return executar_programa(
        carregar(caminho), permissoes, argumentos, max_recursao, max_passos
    )
