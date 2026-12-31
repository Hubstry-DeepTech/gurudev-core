"""
GuruDev — compilador: da AST para a representacao intermediaria (IR).

    fonte .guru -> AST -> IR -> arquivo .gurub -> GVM

O compilador traduz o subconjunto da linguagem que a maquina virtual v0.1
executa: literais, variaveis, operadores, se, enquanto, para, para-cada,
break, continue, funcoes, retorno, listas, objetos, metodos nativos, blocos
`[bloco]` (com a coordenada da GuruMatrix) e `serie`.

O que fica fora e recusado aqui, com a linha, e nunca traduzido para algo
de resultado diferente: classes e `super`, `importar`, `tentar`/`capturar`,
compensacao (COMPENSATE esta reservado), `paralelo` (PARALLELIZE esta
reservado), subescritas, `em`, plasticidade e modulacao.

A ordem de avaliacao e as mensagens de erro seguem o interpretador
(gurudev/interpreter.py), que e o gabarito.
"""

from . import ast_nodes as A
from . import gurumatrix as _gm
from . import ir
from .erros import GuruDevError

NOME_DO_COMPILADOR = "GuruCompiler 1.0 (GuruMatrix 5D Ready)"

_EXPRESSOES = (
    A.Literal,
    A.Identificador,
    A.ArrayLiteral,
    A.ObjetoLiteral,
    A.AcessoIndice,
    A.AcessoPropriedade,
    A.ChamadaFuncao,
    A.ChamadaMetodo,
    A.OperacaoBinaria,
    A.OperacaoUnaria,
)


class ErroDeCompilacao(GuruDevError):
    """Programa que o compilador nao traduz para a GVM v0.1."""

    def __init__(self, mensagem, linha=None, arquivo=None):
        sufixo = f" (linha {linha})" if linha else ""
        super().__init__(f"{mensagem}{sufixo}")
        self.linha = linha or None
        self.arquivo = arquivo


def _nao_suportado(o_que, no, detalhe=""):
    extra = f": {detalhe}" if detalhe else ""
    return ErroDeCompilacao(
        f"{o_que} nao e suportado pela maquina virtual v0.1{extra}",
        getattr(no, "lineno", 0),
    )


# Variaveis temporarias da atribuicao composta em item e atributo. "@" nao
# existe em nomes da linguagem: o programa nao consegue escreve-las nem le-las.
_TEMP_ALVO = "@alvo"
_TEMP_INDICE = "@indice"


def _interno(nome):
    return not isinstance(nome, str) or nome.startswith("_")


def _mensagem_nome_interno(nome):
    return f"acesso a '{nome}' nao permitido: nomes iniciados por '_' sao internos"


def _raiz_do_caminho(destino):
    """Nome da variavel de onde parte a, a[0], a.b[1].c; None se nao parte."""
    while isinstance(destino, (A.AcessoIndice, A.AcessoPropriedade)):
        if isinstance(destino, A.AcessoIndice):
            destino = destino.alvo
        else:
            destino = destino.objeto
    nome = destino.nome if isinstance(destino, A.Identificador) else destino
    return nome if isinstance(nome, str) else None


def _eh_super(objeto):
    nome = objeto.nome if isinstance(objeto, A.Identificador) else objeto
    return isinstance(nome, str) and nome == "super"


class _Laco:
    def __init__(self, escopos, itens_na_pilha):
        self.escopos = escopos  # escopos abertos no nivel do laco
        self.itens_na_pilha = itens_na_pilha  # iterador do para-cada
        self.saidas = []  # JUMPs de break a corrigir
        self.proximas = []  # JUMPs de continue a corrigir


class _Unidade:
    """Um bloco de codigo em construcao."""

    def __init__(self, tipo):
        self.bloco = ir.BlocoIR(tipo=tipo)
        self.lacos = []
        self.escopos = 0
        self.linha = 0
        self.herdada = True


class Compilador:
    def __init__(self, fonte=""):
        self.programa = ir.ProgramaIR(fonte=fonte, compilador=NOME_DO_COMPILADOR)
        self._indice_da_constante = {}
        self._paradigmas = _gm.Paradigmas()
        self._unidades = []
        self._coord = None

    # -------------------------------------------------------- tabelas

    def _k(self, valor):
        """Indice da constante, criada se ainda nao existe."""
        if isinstance(valor, float):
            chave = ("float", repr(valor))
        else:
            chave = (type(valor).__name__, valor)
        indice = self._indice_da_constante.get(chave)
        if indice is None:
            indice = len(self.programa.constantes)
            self.programa.constantes.append(valor)
            self._indice_da_constante[chave] = indice
        return indice

    def _ks(self, texto):
        """Constante de texto, ou None para texto ausente."""
        if texto is None or texto == "":
            return None
        return self._k(str(texto))

    @staticmethod
    def _caso(no):
        caso = getattr(no, "caso_gramatical", None)
        if caso is None:
            return None
        if caso not in ir.CASOS:
            raise _nao_suportado(f"caso gramatical '{caso}'", no)
        return caso

    # -------------------------------------------------------- emissao

    @property
    def _u(self):
        return self._unidades[-1]

    def _emitir(self, op, *args, sem_linha=False):
        u = self._u
        instr = ir.Instrucao(
            op,
            tuple(args),
            0 if sem_linha else u.linha,
            True if sem_linha else u.herdada,
            self._coord,
        )
        u.bloco.instrucoes.append(instr)
        return len(u.bloco.instrucoes) - 1

    def _aqui(self):
        return len(self._u.bloco.instrucoes)

    def _apontar(self, posicao, alvo=None):
        """Corrige o alvo de um salto emitido antes de o destino existir."""
        instr = self._u.bloco.instrucoes[posicao]
        instr.args = (self._aqui() if alvo is None else alvo,)

    def _no(self, no):
        """Passa a emitir com a linha do no; devolve o estado anterior."""
        u = self._u
        anterior = (u.linha, u.herdada)
        linha = getattr(no, "lineno", 0)
        if linha:
            u.linha, u.herdada = linha, False
        else:
            u.herdada = True
        return anterior

    def _voltar(self, anterior):
        self._u.linha, self._u.herdada = anterior

    # -------------------------------------------------------- programa

    def compilar(self, ast):
        if not isinstance(ast, A.Programa):
            raise ErroDeCompilacao("AST vazia")
        self._unidades.append(_Unidade(ir.TIPO_PRINCIPAL))
        self.programa.blocos.append(self._u.bloco)
        for elemento in ast.elementos:
            self._oracao(elemento)
        self._emitir("HALT", sem_linha=True)
        self._unidades.pop()
        self.programa.paradigmas = self._paradigmas.rotulos()
        return ir.verificar(self.programa)

    # -------------------------------------------------------- oracoes

    def _oracoes(self, lista):
        for no in lista or []:
            self._oracao(no)

    def _oracao(self, no):
        if no is None:
            return
        anterior = self._no(no)
        try:
            if isinstance(no, _EXPRESSOES):
                self._expressao_do_no(no)
                self._emitir("POP")
                return
            metodo = getattr(self, "_o_" + type(no).__name__, None)
            if metodo is None:
                raise _nao_suportado(f"a construcao {type(no).__name__}", no)
            metodo(no)
        finally:
            self._voltar(anterior)

    def _o_AnotacaoSemantica(self, no):
        pass  # o interpretador tambem nao a executa

    def _o_Bloco(self, no):
        if no.compensacao is not None:
            raise ErroDeCompilacao(
                "bloco de compensacao: COMPENSATE esta reservado e nao e "
                "compilado nesta versao",
                getattr(no.compensacao, "lineno", 0) or no.lineno,
            )
        if no.subescritas:
            primeira = no.subescritas[0]
            raise _nao_suportado(
                "subescrita em outra linguagem",
                primeira if primeira.lineno else no,
                primeira.linguagem,
            )
        if no.plastico is not None:
            raise _nao_suportado("bloco plastico", no)
        if no.modulacao is not None:
            raise _nao_suportado("bloco de modulacao", no)
        coord = _gm.coordenada_da_sobrescrita(no.sobrescrita)  # ErroDeEixo com linha
        indices = coord.indices(self._paradigmas)
        linha = no.lineno or getattr(no.sobrescrita, "lineno", 0) or 0
        self.programa.coordenadas.append(
            ir.CoordenadaIR(tuple(indices), linha, tuple(coord.anotacoes))
        )
        externa = self._coord
        self._coord = len(self.programa.coordenadas) - 1
        try:
            self._emitir("TAG", self._coord)
            self._oracoes(no.codigo)
        finally:
            self._coord = externa

    def _o_ExecucaoSerie(self, no):
        self._oracoes(no.corpo)

    def _o_ExecucaoParalelo(self, no):
        raise ErroDeCompilacao(
            "paralelo: PARALLELIZE esta reservado e nao e compilado nesta versao",
            no.lineno,
        )

    def _o_ExecucaoEm(self, no):
        raise _nao_suportado("execucao em outra linguagem", no, str(no.linguagem))

    def _o_SubescritaLinguagem(self, no):
        raise _nao_suportado("subescrita em outra linguagem", no, str(no.linguagem))

    def _o_Importacao(self, no):
        raise _nao_suportado("importar", no)

    def _o_Tentar(self, no):
        raise _nao_suportado("tentar/capturar", no)

    def _o_DefinicaoClasse(self, no):
        raise _nao_suportado("classe", no, str(no.nome))

    def _o_DeclaracaoVariavel(self, no):
        nulo_literal = isinstance(no.valor, A.Literal) and no.valor.tipo == "null"
        if no.valor:
            self._expressao(no.valor)
        else:
            self._emitir("LOAD", self._k(None))
        marcas = (1 if (no.valor is None or nulo_literal) else 0) | (
            2 if no.constante else 0
        )
        self._emitir(
            "DECLARE", self._k(str(no.nome)), self._ks(no.tipo), marcas, self._caso(no)
        )

    def _o_Atribuicao(self, no):
        self._expressao(no.valor)
        nulo_literal = isinstance(no.valor, A.Literal) and no.valor.tipo == "null"
        self._emitir(
            "STORE", self._k(str(no.alvo)), 1 if nulo_literal else 0, self._caso(no)
        )

    def _o_PropAtribuicao(self, no):
        raiz = _raiz_do_caminho(no.objeto)
        if raiz is not None:
            self._emitir("CHECK_CONST", self._k(raiz))
        self._objeto(no.objeto)
        self._expressao(no.valor)
        origem = no.objeto if isinstance(no.objeto, str) else None
        self._emitir("SET_PROP", self._k(str(no.propriedade)), self._ks(origem))

    def _o_AtribuicaoIndice(self, no):
        raiz = _raiz_do_caminho(no.alvo)
        if raiz is not None:
            self._emitir("CHECK_CONST", self._k(raiz))
        self._expressao(no.alvo)
        self._expressao(no.indice)
        self._emitir("CHECK_INDEX")
        self._expressao(no.valor)
        self._emitir("SET_INDEX")

    def _o_AtribuicaoComposta(self, no):
        """a[i] += v e obj.attr += v com as instrucoes ja existentes.

        O alvo (e o indice) e avaliado uma vez e guardado em variavel
        temporaria de um escopo proprio, porque e usado duas vezes: na
        leitura e na gravacao. A ordem e a do interpretador.
        """
        destino = no.alvo
        raiz = _raiz_do_caminho(destino)
        if raiz is not None:
            self._emitir("CHECK_CONST", self._k(raiz))
        operacao = ir.OPCODE_DO_OPERADOR[no.operador]
        alvo = self._k(_TEMP_ALVO)
        u = self._u
        if isinstance(destino, A.AcessoIndice):
            indice = self._k(_TEMP_INDICE)
            self._emitir("PUSH_SCOPE")
            u.escopos += 1
            self._expressao(destino.alvo)
            self._emitir("DECLARE", alvo, None, 1, None)
            self._expressao(destino.indice)
            self._emitir("DECLARE", indice, None, 1, None)
            self._emitir("LOAD_VAR", alvo)
            self._emitir("LOAD_VAR", indice)
            self._emitir("CHECK_INDEX")
            self._emitir("LOAD_VAR", alvo)
            self._emitir("LOAD_VAR", indice)
            self._emitir("GET_INDEX")
            self._expressao(no.valor)
            self._emitir(operacao)
            self._emitir("SET_INDEX")
            u.escopos -= 1
            self._emitir("POP_SCOPE")
            return
        nome = destino.propriedade
        if _interno(nome):
            self._emitir("RAISE", self._k(_mensagem_nome_interno(nome)))
            return
        if _eh_super(destino.objeto):
            raise _nao_suportado("super", no)
        self._emitir("PUSH_SCOPE")
        u.escopos += 1
        self._objeto(destino.objeto)
        self._emitir("DECLARE", alvo, None, 1, None)
        self._emitir("LOAD_VAR", alvo)
        self._emitir("LOAD_VAR", alvo)
        self._emitir("GET_PROP", self._k(nome))
        self._expressao(no.valor)
        self._emitir(operacao)
        origem = destino.objeto if isinstance(destino.objeto, str) else None
        self._emitir("SET_PROP", self._k(nome), self._ks(origem))
        u.escopos -= 1
        self._emitir("POP_SCOPE")

    def _o_DefinicaoFuncao(self, no):
        unidade = _Unidade(ir.TIPO_FUNCAO)
        bloco = unidade.bloco
        indice = len(self.programa.blocos)
        self.programa.blocos.append(bloco)
        bloco.nome = self._k(str(no.nome))
        bloco.retorno = self._ks(getattr(no, "tipo_retorno", None))
        if len(no.parametros) > ir.MAX_PARAMETROS:
            raise _nao_suportado(
                f"funcao com mais de {ir.MAX_PARAMETROS} parametros", no
            )
        for parametro in no.parametros:
            padrao = None
            if getattr(parametro, "valor_padrao", None) is not None:
                padrao = self._bloco_de_expressao(parametro.valor_padrao)
            bloco.parametros.append(
                ir.ParametroIR(
                    self._k(str(parametro.nome)), self._ks(parametro.tipo), padrao
                )
            )
        self._unidades.append(unidade)
        try:
            self._oracoes(no.corpo)
            self._emitir("LOAD", self._k(None), sem_linha=True)
            self._emitir("RETURN", sem_linha=True)
        finally:
            self._unidades.pop()
        self._emitir("DEFINE", indice, 1 if no.caso_gramatical == "VOC" else 0)

    def _bloco_de_expressao(self, no):
        unidade = _Unidade(ir.TIPO_EXPRESSAO)
        indice = len(self.programa.blocos)
        self.programa.blocos.append(unidade.bloco)
        self._unidades.append(unidade)
        try:
            self._expressao(no)
            self._emitir("RETURN", sem_linha=True)
        finally:
            self._unidades.pop()
        return indice

    def _o_Retorno(self, no):
        if no.valor:
            self._expressao(no.valor)
        else:
            self._emitir("LOAD", self._k(None))
        if self._u.bloco.tipo == ir.TIPO_FUNCAO:
            self._emitir("RETURN")
        else:
            self._emitir("POP")
            self._emitir("RAISE", self._k("return fora de funcao"))

    def _sair_do_laco(self, no, nome):
        u = self._u
        if not u.lacos:
            self._emitir("RAISE", self._k(f"{nome} fora de laco"))
            return None
        laco = u.lacos[-1]
        for _ in range(u.escopos - laco.escopos):
            self._emitir("POP_SCOPE")
        return laco

    def _o_Break(self, no):
        laco = self._sair_do_laco(no, "break")
        if laco is not None:
            for _ in range(laco.itens_na_pilha):
                self._emitir("POP")
            laco.saidas.append(self._emitir("JUMP", 0))

    def _o_Continue(self, no):
        laco = self._sair_do_laco(no, "continue")
        if laco is not None:
            laco.proximas.append(self._emitir("JUMP", 0))

    def _em_escopo(self, oracoes):
        u = self._u
        self._emitir("PUSH_SCOPE")
        u.escopos += 1
        self._oracoes(oracoes)
        u.escopos -= 1
        self._emitir("POP_SCOPE")

    def _o_Se(self, no):
        self._expressao(no.condicao)
        para_senao = self._emitir("JUMP_IF_FALSE", 0)
        self._em_escopo(no.corpo_verdadeiro)
        para_fim = self._emitir("JUMP", 0)
        self._apontar(para_senao)
        if isinstance(no.corpo_falso, A.Se):
            self._oracao(no.corpo_falso)
        elif no.corpo_falso:
            self._em_escopo(no.corpo_falso)
        self._apontar(para_fim)
        # o salto final precisa de um destino mesmo no fim do bloco
        self._destino()

    def _destino(self):
        """Garante que o proximo indice seja uma instrucao (alvo de salto)."""
        # Toda unidade termina em HALT ou RETURN, emitidos depois; nada a fazer.

    def _o_Enquanto(self, no):
        u = self._u
        inicio = self._aqui()
        self._expressao(no.condicao)
        para_fim = self._emitir("JUMP_IF_FALSE", 0)
        laco = _Laco(u.escopos, 0)
        u.lacos.append(laco)
        self._em_escopo(no.corpo)
        u.lacos.pop()
        self._emitir("JUMP", inicio)
        self._apontar(para_fim)
        for posicao in laco.saidas:
            self._apontar(posicao)
        for posicao in laco.proximas:
            self._apontar(posicao, inicio)

    def _o_Para(self, no):
        u = self._u
        self._emitir("PUSH_SCOPE")
        u.escopos += 1
        self._oracao(no.inicializacao)
        inicio = self._aqui()
        self._expressao(no.condicao)
        para_fim = self._emitir("JUMP_IF_FALSE", 0)
        laco = _Laco(u.escopos, 0)
        u.lacos.append(laco)
        self._em_escopo(no.corpo)
        u.lacos.pop()
        incremento = self._aqui()
        self._oracao(no.incremento)
        self._emitir("JUMP", inicio)
        self._apontar(para_fim)
        for posicao in laco.saidas:
            self._apontar(posicao)
        for posicao in laco.proximas:
            self._apontar(posicao, incremento)
        u.escopos -= 1
        self._emitir("POP_SCOPE")

    def _o_ParaCada(self, no):
        u = self._u
        self._objeto(no.iteravel)
        self._emitir("ITER")
        inicio = self._aqui()
        para_fim = self._emitir("FOR_NEXT", 0)
        laco = _Laco(u.escopos, 1)
        u.lacos.append(laco)
        self._emitir("PUSH_SCOPE")
        u.escopos += 1
        self._emitir("DECLARE", self._k(str(no.variavel)), None, 1, None)
        self._oracoes(no.corpo)
        u.escopos -= 1
        self._emitir("POP_SCOPE")
        u.lacos.pop()
        self._emitir("JUMP", inicio)
        self._apontar(para_fim)
        for posicao in laco.saidas:
            self._apontar(posicao)
        for posicao in laco.proximas:
            self._apontar(posicao, inicio)

    # -------------------------------------------------------- expressoes

    def _objeto(self, objeto):
        """Alvo dado como no ou como nome de variavel."""
        if isinstance(objeto, A.Node):
            self._expressao(objeto)
        else:
            self._emitir("LOAD_VAR", self._k(str(objeto)))

    def _expressao(self, no):
        if no is None:
            self._emitir("LOAD", self._k(None))
            return
        anterior = self._no(no)
        try:
            if isinstance(no, _EXPRESSOES):
                self._expressao_do_no(no)
            else:
                # oracao em posicao de valor: executa e vale nulo
                metodo = getattr(self, "_o_" + type(no).__name__, None)
                if metodo is None:
                    raise _nao_suportado(f"a construcao {type(no).__name__}", no)
                metodo(no)
                self._emitir("LOAD", self._k(None))
        finally:
            self._voltar(anterior)

    def _expressao_do_no(self, no):
        getattr(self, "_e_" + type(no).__name__)(no)

    def _e_Literal(self, no):
        valor = no.valor
        if not (valor is None or isinstance(valor, (bool, int, float, str))):
            raise _nao_suportado(f"literal do tipo {type(valor).__name__}", no)
        if isinstance(valor, str) and len(valor) > ir.MAX_TEXTO:
            raise _nao_suportado("texto literal longo demais", no)
        self._emitir("LOAD", self._k(valor))

    def _e_Identificador(self, no):
        self._emitir("LOAD_NAME", self._k(str(no.nome)))

    def _e_ArrayLiteral(self, no):
        if len(no.elementos) > ir.MAX_ELEMENTOS:
            raise _nao_suportado("lista literal com elementos demais", no)
        for elemento in no.elementos:
            self._expressao(elemento)
        self._emitir("BUILD_LIST", len(no.elementos))

    def _e_ObjetoLiteral(self, no):
        self._emitir("NEW_OBJECT")
        for chave, valor in zip(no.chaves, no.valores):
            self._expressao(chave)
            self._emitir("CHECK_KEY")
            self._expressao(valor)
            self._emitir("SET_ENTRY")

    def _e_AcessoIndice(self, no):
        self._expressao(no.alvo)
        self._expressao(no.indice)
        self._emitir("GET_INDEX")

    def _e_AcessoPropriedade(self, no):
        if _interno(no.propriedade):
            self._emitir("RAISE", self._k(_mensagem_nome_interno(no.propriedade)))
            self._emitir("LOAD", self._k(None))
            return
        if _eh_super(no.objeto):
            raise _nao_suportado("super", no)
        self._objeto(no.objeto)
        self._emitir("GET_PROP", self._k(no.propriedade))

    def _e_ChamadaFuncao(self, no):
        if len(no.argumentos) > ir.MAX_ARGUMENTOS:
            raise _nao_suportado("chamada com argumentos demais", no)
        caso = self._caso(no)
        self._emitir("RESOLVE", self._k(str(no.nome)), 1 if caso == "VOC" else 0)
        for argumento in no.argumentos:
            self._expressao(argumento)
        self._emitir("CALL", len(no.argumentos), caso)

    def _e_ChamadaMetodo(self, no):
        if _interno(no.metodo):
            self._emitir("RAISE", self._k(_mensagem_nome_interno(no.metodo)))
            self._emitir("LOAD", self._k(None))
            return
        if _eh_super(no.objeto):
            raise _nao_suportado("super", no)
        if len(no.argumentos) > ir.MAX_ARGUMENTOS:
            raise _nao_suportado("chamada com argumentos demais", no)
        self._objeto(no.objeto)
        for argumento in no.argumentos:
            self._expressao(argumento)
        origem = no.objeto if isinstance(no.objeto, str) else None
        self._emitir(
            "CALL_METHOD",
            self._k(no.metodo),
            len(no.argumentos),
            self._ks(origem),
            self._ks(_raiz_do_caminho(no.objeto)),
        )

    def _e_OperacaoBinaria(self, no):
        op = no.operador
        if op in ("&&", "||"):
            self._expressao(no.esquerda)
            salto = self._emitir("AND_JUMP" if op == "&&" else "OR_JUMP", 0)
            self._expressao(no.direita)
            self._emitir("TO_BOOL")
            self._apontar(salto)
            return
        self._expressao(no.esquerda)
        self._expressao(no.direita)
        opcode = ir.OPCODE_DO_OPERADOR.get(op)
        if opcode is None:
            self._emitir("RAISE", self._k(f"operador desconhecido: {op}"))
            self._emitir("POP")
            return
        self._emitir(opcode)

    def _e_OperacaoUnaria(self, no):
        self._expressao(no.operando)
        if no.operador == "-":
            self._emitir("NEG")
        elif no.operador == "!":
            self._emitir("NOT")
        else:
            self._emitir(
                "RAISE", self._k(f"operador unario desconhecido: {no.operador}")
            )


# ------------------------------------------------------------------ entrada


def compilar(ast, fonte=""):
    """AST -> ProgramaIR verificado. Levanta ErroDeCompilacao ou ErroDeEixo."""
    try:
        return Compilador(fonte).compilar(ast)
    except RecursionError:
        raise ErroDeCompilacao("programa aninhado demais para o compilador") from None
    except GuruDevError as erro:
        if erro.arquivo is None and fonte:
            erro.arquivo = fonte
        raise


def compilar_fonte(texto, fonte=""):
    """Texto GuruDev -> ProgramaIR. Erro de sintaxe vira GuruDevError."""
    from .parser import parse_com_erros

    ast, erros = parse_com_erros(texto)
    if erros or ast is None:
        primeiro = erros[0] if erros else {}
        detalhe = primeiro.get("mensagem") or "falha no parsing"
        erro = GuruDevError(f"erro de sintaxe: {detalhe}")
        erro.arquivo = fonte or None
        erro.linha = primeiro.get("linha")
        raise erro
    return compilar(ast, fonte)
