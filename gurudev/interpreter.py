"""GuruDev Interpreter.

Hermeneutic dispatch + compensacao + Alexandria + Quantum.
"""

import copy
import math
import builtins
import os
import textwrap
from .ast_nodes import Bloco  # noqa: F401
from .ast_nodes import AcessoIndice, AcessoPropriedade
from .ast_nodes import DeclaracaoVariavel, DefinicaoFuncao
from .ast_nodes import Identificador, Importacao, Literal, Node, Se
from .erros import GuruDevError, SaidaPrograma
from .nativas import ArrayMethods, Builtins, ObjectMethods, StringMethods, _iguais
from .instancia import EspacoDeClasse, FuncaoValor, Instancia, Modulo
from .sistema import Sistema

NATIVAS = Builtins.registro()
# pi e euler: valem quando o programa nao declara variavel com o mesmo nome.
CONSTANTES = {nome: v for nome, v in NATIVAS.items() if not callable(v)}


def _eh_numero(v) -> bool:
    """Retorna True se v for Int ou Float, excluindo Bool."""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _nome_tipo(v) -> str:
    """Retorna nome legivel do tipo GuruDev de um valor."""
    if isinstance(v, bool):
        return "Bool"
    if isinstance(v, int):
        return "Int"
    if isinstance(v, float):
        return "Float"
    if isinstance(v, str):
        return "String"
    if isinstance(v, list):
        return "Array"
    if isinstance(v, dict):
        return "Object"
    if isinstance(v, Instancia):
        return v.classe
    if isinstance(v, FuncaoValor):
        return "Funcao"
    if isinstance(v, Modulo):
        return "Modulo"
    if v is None:
        return "Void"
    return type(v).__name__


def _erro_operador(op, *valores, lineno=0) -> "GuruDevError":
    """Cria GuruDevError descritivo com operador, tipos e linha."""
    tipos = " e ".join(_nome_tipo(v) for v in valores)
    sufixo = f" (linha {lineno})" if lineno else ""
    return GuruDevError(f"operador '{op}' nao suportado para {tipos}{sufixo}")


def _na_linha(n) -> str:
    lineno = getattr(n, "lineno", 0)
    return f" (linha {lineno})" if lineno else ""


def _descrever(origem, valor) -> str:
    """Nome da variavel ou, em expressao encadeada, o tipo do valor."""
    return f"'{origem}'" if isinstance(origem, str) else _nome_tipo(valor)


# Contrato de tipos dos atributos de classe. Apenas os tipos primitivos
# abaixo sao verificados; tipos de usuario (outra classe) ainda nao.
# bool e excluido de Int/Float porque, em Python, bool herda de int.
_TIPOS_VERIFICADOS = {
    "String": lambda v: isinstance(v, str),
    "Int": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "Float": _eh_numero,
    "Bool": lambda v: isinstance(v, bool),
    "Array": lambda v: isinstance(v, list),
}

_TIPOS_MULTIMODAIS = frozenset(
    {"Formula", "Temporal", "Imagem", "Audio", "Video", "Tabela", "Grafo"}
)


class ReturnSignal(Exception):
    def __init__(self, value=None):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


HERMENEUTIC_ORDINAL = {
    "literal": 1,
    "alegorico": 2,
    "moral": 3,
    "mistico": 4,
    "funcional": 5,
    "estetico": 6,
    "ontologico": 7,
    "holistico": 8,
    "matematico": 9,
    "simbolico": 10,
    "parabolico": 11,
    "historico": 12,
    "linguistico": 13,
}


# ================================================================
# FRONTEIRA COM O PYTHON (seguranca)
# ================================================================
# O interpretador manipula objetos Python. Um programa GuruDev nao deve
# alcancar atributos internos desses objetos, como __class__ ou __dict__.
# Regras, aplicadas a acesso de propriedade e a chamada de metodo:
#   1. nomes iniciados por "_" sao recusados em qualquer valor
#      (GuruDevError);
#   2. o Python so e consultado (getattr) para objetos cujo tipo esteja
#      numa allowlist explicita de interoperabilidade, vazia por padrao
#      (Interpreter.tipos_interop). Nenhum outro objeto tem atributo ou
#      metodo Python resolvido;
#   3. valores basicos expoem apenas os metodos da linguagem
#      (StringMethods/ArrayMethods).
# Compatibilidade: propriedade que a linguagem nao conhece continua
# valendo None, como antes; a diferenca e que o Python nao e mais
# consultado para descobri-la.
# Isto restringe a superficie, mas NAO e um sandbox: codigo de terceiros
# deve rodar tambem com isolamento do sistema operacional.
TIPOS_INTEROP_PADRAO = ()


def _fora_de_laco(sinal):
    """Mensagem para break/continue que escapou de um laco."""
    nome = "break" if isinstance(sinal, BreakSignal) else "continue"
    return f"{nome} fora de laco"


def _erro_de_sintaxe(caminho, erros):
    """GuruDevError para um arquivo que nao passou pela analise."""
    primeiro = erros[0] if erros else {}
    detalhe = primeiro.get("mensagem") or "falha no parsing"
    erro = GuruDevError(f"erro de sintaxe em '{caminho}': {detalhe}")
    erro.arquivo = caminho
    erro.linha = primeiro.get("linha")
    return erro


def _nome_interno(nome):
    return not isinstance(nome, str) or nome.startswith("_")


def _recusar_nome_interno(nome):
    if _nome_interno(nome):
        raise GuruDevError(
            f"acesso a '{nome}' nao permitido: nomes iniciados por '_' " "sao internos"
        )


def _aridade(fn):
    """(minimo, maximo) de argumentos aceitos pela funcao."""
    obrigatorios = [
        p for p in fn.parametros if getattr(p, "valor_padrao", None) is None
    ]
    return len(obrigatorios), len(fn.parametros)


def _membro(obj, nome):
    """Valor de um Object, ou membro lido pela classe (inclui os herdados)."""
    if not isinstance(obj, EspacoDeClasse):
        return obj.get(nome)
    for classe in obj.linhagem():
        if nome in classe:
            valor = classe[nome]
            if isinstance(valor, DefinicaoFuncao):
                return FuncaoValor(valor.nome, valor, classe["__ambiente__"])
            return valor
    return None


class Ambiente:
    """Ambiente de execucao com suporte a escopos, congelamento e classes."""

    def __init__(self, pai=None):
        self.vars = {}
        self.tipos = {}
        self.funcs = {}
        self.classes = {}
        self.frozen = set()
        self.pai = pai
        self.metodo_de = None  # (instancia, classe dona), em chamada de metodo
        self.arquivo = None  # so no ambiente raiz de um arquivo .guru

    def raiz(self):
        """Ambiente do arquivo (ou do programa) a que este escopo pertence."""
        atual = self
        while atual.pai is not None:
            atual = atual.pai
        return atual

    def get(self, nome):
        if nome in self.vars:
            return self.vars[nome]
        if self.pai:
            return self.pai.get(nome)
        raise GuruDevError(f"variavel '{nome}' nao definida")

    def set(self, nome, valor):
        atual = self
        while atual is not None:
            if nome in atual.vars:
                if nome in atual.frozen:
                    raise GuruDevError(f"'{nome}' e constante e nao pode mudar")
                atual.vars[nome] = valor
                return
            atual = atual.pai
        raise GuruDevError(f"variavel '{nome}' nao declarada")

    def decl(self, nome, valor, tipo=None, freeze=False):
        if nome in self.frozen:
            raise GuruDevError(f"'{nome}' e constante e nao pode mudar")
        self.vars[nome] = valor
        if tipo is not None:
            self.tipos[nome] = tipo
        if freeze:
            self.frozen.add(nome)

    def get_func(self, nome):
        if nome in self.funcs:
            return self.funcs[nome]
        if self.pai:
            return self.pai.get_func(nome)
        return None

    def congelada(self, nome):
        """True se o nome visivel foi declarado com `constante`."""
        atual = self
        while atual is not None:
            if nome in atual.vars:
                return nome in atual.frozen
            atual = atual.pai
        return False

    def valor_ou_funcao(self, nome):
        """Variavel ou funcao com esse nome, no escopo mais proximo, ou None."""
        atual = self
        while atual is not None:
            if nome in atual.vars:
                return atual.vars[nome]
            if nome in atual.funcs:
                return FuncaoValor(nome, atual.funcs[nome], atual)
            atual = atual.pai
        return None

    def funcao_chamavel(self, nome):
        """Funcao que `nome(...)` chama: definida ou guardada em variavel."""
        atual = self
        while atual is not None:
            valor = atual.vars.get(nome)
            if isinstance(valor, FuncaoValor):
                return valor
            if nome in atual.funcs:
                return FuncaoValor(nome, atual.funcs[nome], atual)
            atual = atual.pai
        return None

    def __deepcopy__(self, memo):
        # Copiar um valor (caso ABL) nao pode duplicar o ambiente de definicao.
        return self

    def has(self, nome):
        if nome in self.vars:
            return True
        if self.pai:
            return self.pai.has(nome)
        return False

    def ambiente_da_variavel(self, nome):
        """Ambiente em que a variavel visivel com esse nome foi declarada."""
        atual = self
        while atual is not None and nome not in atual.vars:
            atual = atual.pai
        return atual

    def tipo_de(self, nome):
        atual = self
        while atual is not None:
            if nome in atual.vars:
                return atual.tipos.get(nome)
            atual = atual.pai
        return None


class Interpreter:
    """Interpretador tree-walking GuruDev com dispatch hermeneutico e Alexandria."""

    MAX_RECURSAO = 100

    def __init__(
        self,
        max_recursao=None,
        allow_foreign_exec: bool = False,
        permissoes=None,
        argumentos=None,
    ):
        self.env = Ambiente()
        # Arquivos, argumentos e saida. Sem `permissoes`, o programa nao le,
        # nao grava e nao importa arquivos (uso embutido em outro sistema).
        self.sistema = Sistema(permissoes, argumentos)
        self.nativas = dict(NATIVAS)
        self.nativas.update(self.sistema.nativas())
        self.codigo_saida = None  # preenchido quando o programa chama sair()
        self._modulos = {}  # caminho real -> Modulo (cada arquivo, uma vez)
        self._carregando = []  # caminhos reais em carga, para achar ciclos
        self._despacho = {}  # tipo de no -> metodo _x_*
        self.max_recursao = (
            self.MAX_RECURSAO if max_recursao is None else int(max_recursao)
        )
        self.allow_foreign_exec = bool(allow_foreign_exec)
        self._profundidade_chamada = 0
        # allowlist de tipos Python cujos atributos/metodos publicos podem
        # ser usados pelo programa (ver "FRONTEIRA COM O PYTHON")
        self.tipos_interop = tuple(TIPOS_INTEROP_PADRAO)
        self.call_log = []
        self.recipients = {}
        self.subscrita_analyses = []
        self.last_subscrita_result = None
        self.semantic_analyzer = None
        self.significance_vectors = []
        self.hermeneutic_log = []
        self.quantum_results = []
        self._hermeneutic_handlers = {
            "literal": self._h_literal,
            "ontologico": self._h_ontologico,
        }
        self._init_alexandria()

    def _init_alexandria(self):
        try:
            from .semantic_analyzer import SemanticAnalyzer

            self.semantic_analyzer = SemanticAnalyzer()
        except Exception:
            pass
        self._quantum_interface_available = False
        try:
            from alexandria.core.quantum_interface import (
                classificar_delegacao,
                classificar_por_nome,
                verificar_contencao,
                PERFIS_CONJECTURAIS,
                PERFIS_ALGORITMOS,
            )

            self._quantum_interface_available = True
            self._qi_classificar = classificar_delegacao
            self._qi_classificar_nome = classificar_por_nome
            self._qi_verificar = verificar_contencao
            self._qi_perfis = PERFIS_CONJECTURAIS
            self._qi_algoritmos = PERFIS_ALGORITMOS
        except Exception:
            pass

    def interpretar(self, ast):
        """Executa a AST. Se o programa chamar sair(), `codigo_saida` guarda
        o codigo e a execucao termina aqui, sem excecao."""
        if ast is None:
            raise GuruDevError("AST vazia")
        try:
            self._x(ast)
        except SaidaPrograma as saida:
            self.codigo_saida = saida.codigo
        except RecursionError:
            raise GuruDevError("profundidade maxima de recursao excedida") from None
        except ReturnSignal:
            raise GuruDevError("return fora de funcao")
        except (BreakSignal, ContinueSignal) as sinal:
            raise GuruDevError(_fora_de_laco(sinal))
        return self

    def executar_arquivo(self, caminho):
        """Le, analisa e executa um arquivo .guru como programa principal.

        Importacoes do programa partem da pasta deste arquivo. A leitura do
        proprio arquivo e pedida por quem chama, por isso nao depende das
        permissoes do programa.
        """
        from .parser import parse_com_erros

        fonte = self.sistema.ler_texto(caminho, "executar")
        ast, erros = parse_com_erros(fonte)
        if erros or ast is None:
            raise _erro_de_sintaxe(caminho, erros)
        self.definir_arquivo_principal(caminho)
        return self.interpretar(ast)

    def definir_arquivo_principal(self, caminho):
        """Informa de que arquivo veio a AST que sera interpretada.

        Serve para as mensagens de erro, para resolver importacoes relativas
        e para recusar um modulo que importe o proprio programa principal.
        """
        self.env.raiz().arquivo = caminho
        self._carregando[:] = [os.path.realpath(caminho)]

    def _x(self, node):
        if node is None:
            return None
        tipo = type(node)
        try:
            handler = self._despacho[tipo]
        except KeyError:
            handler = getattr(self, "_x_" + tipo.__name__, None)
            self._despacho[tipo] = handler
        if handler is None:
            return None
        try:
            return handler(node)
        except GuruDevError as erro:
            # O no mais interno com linha conhecida diz onde o programa falhou.
            if erro.linha is None and node.lineno:
                erro.linha = node.lineno
                erro.arquivo = self.env.raiz().arquivo
            raise

    # Expressao e oracao seguem o mesmo caminho; um nome so, um quadro a menos
    # de pilha por expressao avaliada.
    _e = _x

    def _avaliar_em(self, node, ambiente):
        """Avalia uma expressao em outro ambiente e restaura o atual."""
        old = self.env
        self.env = ambiente
        try:
            return self._e(node)
        finally:
            self.env = old

    # ================================================================
    # HERMENEUTIC DISPATCH
    # ================================================================

    def _exec_bloco_com_compensacao(self, bloco):
        """Executa codigo + subescritas com compensacao condicional (so em except)."""
        try:
            for stmt in bloco.codigo:
                self._x(stmt)
            if hasattr(bloco, "subescritas") and bloco.subescritas:
                for sub in bloco.subescritas:
                    self._x(sub)
        except (ReturnSignal, BreakSignal, ContinueSignal):
            raise
        except Exception:
            if bloco.compensacao:
                if bloco.compensacao.erros:
                    for err_block in bloco.compensacao.erros:
                        self._x(err_block)
                    return
                elif bloco.compensacao.alternativas:
                    for alt in bloco.compensacao.alternativas:
                        self._x(alt)
                    return
            raise

    def _h_literal(self, bloco):
        """Nivel Literal: executa diretamente, sem anotacao."""
        self._exec_bloco_com_compensacao(bloco)

    def _h_ontologico(self, bloco):
        """Nivel Ontologico: executa e calcula Significance Vector R5 + R6."""
        self._exec_bloco_com_compensacao(bloco)
        sv = self._significance_vector(bloco)
        # R6 hexarrelacional quando paradigma quantico
        if self._is_quantum_paradigm(bloco.gm_paradigma):
            r6 = self._hexarelational_vector(bloco)
            sv["r6_hexarrelacional"] = r6["vector"]
            sv["r6_norm"] = r6["norm"]
            sv["r6_fonte"] = r6["fonte"]
        self.significance_vectors.append(sv)

    def _h_default(self, bloco):
        """Nivel padrao: executa + anota nivel hermeneutico."""
        self._exec_bloco_com_compensacao(bloco)
        if bloco.gm_hermeneutica:
            self.hermeneutic_log.append(bloco.gm_hermeneutica)

    # ================================================================
    # SIGNIFICANCE VECTOR (R5) + HEXARRELACIONAL (R6)
    # ================================================================

    def _significance_vector(self, bloco):
        """Calcula Significance Vector R5 e norma Euclidiana."""
        v0 = self._categorical_hash(bloco.gm_ontologia)
        v1 = self._categorical_hash(bloco.gm_campo)
        v2 = HERMENEUTIC_ORDINAL.get(bloco.gm_hermeneutica, 0) / 13.0
        v3 = self._categorical_hash(bloco.gm_tempo)
        v4 = self._categorical_hash(bloco.gm_paradigma)
        norm = math.sqrt(v0 * v0 + v1 * v1 + v2 * v2 + v3 * v3 + v4 * v4)
        return {
            "vector": [v0, v1, v2, v3, v4],
            "norm": round(norm, 6),
            "gm_ontologia": bloco.gm_ontologia,
            "gm_campo": bloco.gm_campo,
            "gm_hermeneutica": bloco.gm_hermeneutica,
            "gm_tempo": bloco.gm_tempo,
            "gm_paradigma": bloco.gm_paradigma,
        }

    def _is_quantum_paradigm(self, paradigma):
        """Verifica se o paradigma indica contexto quantico."""
        if paradigma is None:
            return False
        p = paradigma.lower()
        quantum_markers = [
            "quantico",
            "quantica",
            "quantum",
            "qiskit",
            "q#",
            "cirq",
            "pennylane",
            "gate-based",
            "variacional",
            "hibrido",
            "vqe",
            "qaoa",
            "shor",
            "grover",
        ]
        return any(marker in p for marker in quantum_markers)

    def _hexarelational_vector(self, bloco):
        """
        Calcula vetor hexarrelacional R6 (rho1-rho6) para blocos quanticos.

        Se gm_paradigma corresponder a uma linguagem/algoritmo conhecido,
        usa o perfil conjectural. Caso contrario, computa a partir das
        dimensoes do bloco via hash categorico.

        Returns:
            Dicionario com vector (6 floats), norm, fonte
        """
        if self._quantum_interface_available:
            paradigma = (bloco.gm_paradigma or "").lower()
            # Buscar perfil conjectural por nome
            for nome, dados in self._qi_perfis.items():
                if nome.lower() in paradigma:
                    rho = dados["rho"]
                    fonte = dados.get("fonte", "PERFIS_CONJECTURAIS")
                    norm = math.sqrt(sum(v * v for v in rho))
                    return {
                        "vector": rho,
                        "norm": round(norm, 6),
                        "fonte": fonte,
                    }
            for nome, dados in self._qi_algoritmos.items():
                if nome.lower() in paradigma:
                    rho = dados["rho"]
                    fonte = dados.get("fonte", "PERFIS_ALGORITMOS")
                    norm = math.sqrt(sum(v * v for v in rho))
                    return {
                        "vector": rho,
                        "norm": round(norm, 6),
                        "fonte": fonte,
                    }

        # Fallback: computar R6 via hash categorico das dimensoes do bloco
        dimensoes = [
            bloco.gm_ontologia or "",
            bloco.gm_campo or "",
            bloco.gm_hermeneutica or "",
            bloco.gm_tempo or "",
            bloco.gm_paradigma or "",
            "quantico",  # 6a dimensao: paradigma quantico
        ]
        rho = [self._categorical_hash(d) for d in dimensoes]
        norm = math.sqrt(sum(v * v for v in rho))
        return {
            "vector": rho,
            "norm": round(norm, 6),
            "fonte": "hash_categorico_fallback",
        }

    @staticmethod
    def _categorical_hash(value):
        """Converte string categorica para float em [0, 1]."""
        if value is None:
            return 0.0
        h = 0
        for ch in value:
            h = (h * 31 + ord(ch)) % 997
        return h / 997.0

    # ================================================================
    # PROGRAMA / BLOCO
    # ================================================================

    def _x_Programa(self, n):
        for elem in n.elementos:
            self._x(elem)

    def _x_Bloco(self, n):
        handler = self._hermeneutic_handlers.get(n.gm_hermeneutica, self._h_default)
        handler(n)
        if n.plastico:
            self._x(n.plastico)
        if n.modulacao:
            self._x(n.modulacao)

    # ================================================================
    # DECLARACOES
    # ================================================================

    def _x_DeclaracaoVariavel(self, n):
        val = self._e(n.valor) if n.valor else None
        eh_literal_nulo = isinstance(n.valor, Literal) and n.valor.tipo == "null"
        self._verificar_tipo(
            n.tipo,
            val,
            f"variavel '{n.nome}'",
            permitir_nulo=(n.valor is None or eh_literal_nulo),
        )
        caso = n.caso_gramatical
        if caso == "ABL" and val is not None:
            val = copy.deepcopy(val)
        self.env.decl(n.nome, val, tipo=n.tipo, freeze=n.constante)
        if caso == "DAT":
            self.recipients[n.nome] = val

    def _x_DefinicaoFuncao(self, n):
        self.env.funcs[n.nome] = n
        if n.caso_gramatical == "VOC":
            self.call_log.append(n.nome)

    def _x_DefinicaoClasse(self, n):
        mae = None
        if n.superclasse:
            mae = self._classe_declarada(n.superclasse, f"classe mae de '{n.nome}'")
        interfaces = [
            self._classe_declarada(i, f"interface de '{n.nome}'") for i in n.interfaces
        ]
        class_ns = EspacoDeClasse(
            __name__=n.nome, __mae__=mae, __interfaces__=interfaces
        )
        metodos = {}
        atributos = []
        for membro in n.membros:
            if isinstance(membro, DefinicaoFuncao):
                class_ns[membro.nome] = membro
                metodos[membro.nome] = membro
            elif isinstance(membro, Importacao):
                raise GuruDevError(
                    "importar so pode aparecer no nivel do arquivo, "
                    f"nao dentro da classe '{n.nome}'"
                )
            elif isinstance(membro, DeclaracaoVariavel):
                if membro.constante:
                    raise GuruDevError(
                        f"atributo constante ainda nao e suportado: "
                        f"{n.nome}.{membro.nome}"
                    )
                atributos.append(membro)
        class_ns["__metodos__"] = metodos
        class_ns["__ambiente__"] = self.env
        class_ns["__atributos__"] = atributos
        self._conferir_atributos_herdados(class_ns)
        for interface in interfaces:
            self._conferir_interface(class_ns, interface)
        self.env.decl(n.nome, class_ns)
        self.env.classes[n.nome] = class_ns

    def _classe_declarada(self, nome, papel):
        classe = self._buscar_classe(nome)
        if classe is None:
            raise GuruDevError(f"{papel} nao existe: declare '{nome}' antes")
        return classe

    def _conferir_atributos_herdados(self, classe):
        """Atributo herdado so pode ser redeclarado com o mesmo tipo."""
        if classe["__mae__"] is None:
            return
        herdados = classe["__mae__"].atributos()
        for decl in classe["__atributos__"]:
            if decl.nome not in herdados:
                continue
            antes, dona = herdados[decl.nome]
            tipos = [
                self._buscar_classe(d.tipo, c["__ambiente__"]) if d.tipo else None
                for d, c in ((antes, dona), (decl, classe))
            ]
            if antes.tipo != decl.tipo or (
                None not in tipos and tipos[0] is not tipos[1]
            ):
                raise GuruDevError(
                    f"atributo '{decl.nome}' de '{classe['__name__']}' tem outro "
                    f"tipo na classe mae '{dona['__name__']}': {antes.tipo}"
                )

    def _conferir_interface(self, classe, interface):
        """Exige os metodos da interface, aceitando as mesmas quantidades."""
        nomes = {m for c in interface.linhagem() for m in c["__metodos__"]}
        for nome in sorted(nomes - {"iniciar"}):
            pedido, _ = interface.metodo(nome)
            feito, _ = classe.metodo(nome)
            if feito is None:
                raise GuruDevError(
                    f"classe '{classe['__name__']}' nao tem o metodo '{nome}' "
                    f"da interface '{interface['__name__']}'"
                )
            minimo, maximo = _aridade(pedido)
            if _aridade(feito)[0] > minimo or _aridade(feito)[1] < maximo:
                raise GuruDevError(
                    f"metodo '{nome}' de '{classe['__name__']}' nao aceita os "
                    f"mesmos argumentos da interface '{interface['__name__']}'"
                )

    def _x_PropAtribuicao(self, n):
        self._recusar_imutavel(n.objeto, n)
        if isinstance(n.objeto, Node):
            obj = self._e(n.objeto)
        else:
            obj = self.env.get(n.objeto)
        if isinstance(obj, EspacoDeClasse):
            # __metodos__, __ambiente__... sao do interpretador
            _recusar_nome_interno(n.propriedade)
        val = self._e(n.valor)
        if isinstance(obj, Instancia):
            decl, dona = obj.definicao.atributos().get(n.propriedade, (None, None))
            if decl is not None:
                self._verificar_tipo(
                    decl.tipo,
                    val,
                    f"{obj.classe}.{n.propriedade}",
                    permitir_nulo=True,
                    ambiente=dona["__ambiente__"],
                )
            obj.atributos[n.propriedade] = val
            return
        if isinstance(obj, dict):
            obj[n.propriedade] = val
            return
        raise GuruDevError(
            f"nao e possivel atribuir '{n.propriedade}' em {_descrever(n.objeto, obj)}"
        )

    def _x_Atribuicao(self, n):
        val = self._e(n.valor)
        caso = n.caso_gramatical
        if caso == "ABL" and val is not None:
            val = copy.deepcopy(val)
        tipo_decl = self.env.tipo_de(n.alvo)
        eh_literal_nulo = isinstance(n.valor, Literal) and n.valor.tipo == "null"
        if tipo_decl:
            self._verificar_tipo(
                tipo_decl,
                val,
                f"variavel '{n.alvo}'",
                permitir_nulo=eh_literal_nulo,
                ambiente=self.env.ambiente_da_variavel(n.alvo),
            )
        if caso is not None:
            if self.env.has(n.alvo):
                self.env.set(n.alvo, val)
            else:
                self.env.decl(n.alvo, val)
            if caso == "DAT":
                self.recipients[n.alvo] = val
        else:
            self.env.set(n.alvo, val)

    # ================================================================
    # CHAMADAS
    # ================================================================

    def _executar_funcao(self, fn, call_env, args, amb_def, caso=None):
        """Valida aridade/tipos, controla recursao e executa corpo de funcao."""
        if self._profundidade_chamada >= self.max_recursao:
            raise GuruDevError("profundidade maxima de recursao excedida")
        self._ligar_parametros(fn, args, call_env, amb_def)
        old = self.env
        self.env = call_env
        self._profundidade_chamada += 1
        retorno = None
        try:
            for stmt in fn.corpo:
                self._x(stmt)
        except ReturnSignal as r:
            retorno = r.value
        except (BreakSignal, ContinueSignal) as sinal:
            # break/continue nao atravessam a fronteira da funcao
            raise GuruDevError(_fora_de_laco(sinal))
        finally:
            self._profundidade_chamada -= 1
            self.env = old
        tipo_ret = getattr(fn, "tipo_retorno", None)
        if tipo_ret:
            self._verificar_tipo(
                tipo_ret,
                retorno,
                f"retorno de '{fn.nome}'",
                permitir_nulo=(tipo_ret in ("Void", "Object")),
                ambiente=amb_def,
            )
        if caso == "ABL":
            return copy.deepcopy(retorno)
        return retorno

    def _x_ChamadaFuncao(self, n):
        caso = n.caso_gramatical
        if caso == "VOC":
            self.call_log.append(n.nome)
        fn = self.env.funcao_chamavel(n.nome)
        if fn is None:
            classe = self._buscar_classe(n.nome)
            if classe is not None:
                return self._instanciar(classe, [self._e(a) for a in n.argumentos])
            nativa = self.nativas.get(n.nome)
            if callable(nativa):
                return nativa(*[self._e(a) for a in n.argumentos])
            raise GuruDevError(f"funcao '{n.nome}' indefinida")
        args = [self._e(a) for a in n.argumentos]
        if fn.nativa is not None:
            return fn.nativa(*args)
        # Mesmo caminho de _invocar, escrito aqui para a chamada recursiva
        # ocupar um quadro a menos de pilha.
        call_env = Ambiente() if caso == "INS" else Ambiente(pai=fn.ambiente)
        return self._executar_funcao(
            fn.definicao, call_env, args, fn.ambiente, caso=caso
        )

    def _invocar(self, fn, args, caso=None):
        """Chama uma FuncaoValor, definida no programa ou nativa."""
        if fn.nativa is not None:
            return fn.nativa(*args)
        # escopo lexico: vale o ambiente de definicao, nao o de quem chama
        call_env = Ambiente() if caso == "INS" else Ambiente(pai=fn.ambiente)
        return self._executar_funcao(
            fn.definicao, call_env, args, fn.ambiente, caso=caso
        )

    # ================================================================
    # CLASSES / INSTANCIAS
    # ================================================================

    def _buscar_classe(self, nome, ambiente=None):
        amb = ambiente or self.env
        if "." in nome:
            # modulo.Classe: a classe vive no ambiente do modulo importado
            nome_modulo, nome = nome.split(".", 1)
            modulo = amb.valor_ou_funcao(nome_modulo) if amb.has(nome_modulo) else None
            if not isinstance(modulo, Modulo):
                return None
            return modulo.ambiente.classes.get(nome)
        while amb is not None:
            if nome in amb.classes:
                return amb.classes[nome]
            amb = amb.pai
        return None

    def _instanciar(self, classe, args):
        """Cria a Instancia com os atributos declarados no estado inicial."""
        atributos = {}
        for decl, dona in classe.atributos().values():
            valor = (
                self._avaliar_em(decl.valor, dona["__ambiente__"])
                if decl.valor
                else None
            )
            self._verificar_tipo(
                decl.tipo,
                valor,
                f"{classe['__name__']}.{decl.nome}",
                permitir_nulo=(decl.valor is None),
                ambiente=dona["__ambiente__"],
            )
            atributos[decl.nome] = valor
        inst = Instancia(classe["__name__"], classe, atributos)
        construtor, dona = inst.metodo("iniciar")
        if construtor is not None:
            self._chamar_metodo(inst, construtor, args, dona)
        elif args:
            raise GuruDevError(
                f"construtor de '{classe['__name__']}' espera 0 argumentos, "
                f"recebeu {len(args)}"
            )
        return inst

    def _eh_instancia_de(self, valor, classe):
        """True se valor e desta classe, de uma filha ou de quem a implementa.

        Compara a definicao, nao o nome: duas classes de mesmo nome, em
        lugares diferentes, sao classes diferentes.
        """
        return isinstance(valor, Instancia) and valor.definicao.eh(classe)

    def _verificar_tipo(self, tipo, valor, contexto, permitir_nulo=True, ambiente=None):
        """Valida valor contra tipo declarado (primitivos, Object, Void, classes).

        `ambiente` e onde o tipo foi escrito; sem ele, vale o ambiente atual.
        """
        if not tipo:
            return
        if tipo in _TIPOS_MULTIMODAIS:
            raise GuruDevError(f"tipo multimodal '{tipo}' ainda nao implementado")
        if tipo == "Object":
            return
        if tipo == "Void":
            if valor is not None:
                raise GuruDevError(
                    f"tipo incompativel: {contexto} e Void, "
                    f"recebeu {_nome_tipo(valor)}"
                )
            return
        if valor is None:
            if permitir_nulo:
                return
            raise GuruDevError(f"tipo incompativel: {contexto} e {tipo}, recebeu Void")
        verificador = _TIPOS_VERIFICADOS.get(tipo)
        if verificador is not None:
            if not verificador(valor):
                raise GuruDevError(
                    f"tipo incompativel: {contexto} e {tipo}, "
                    f"recebeu {_nome_tipo(valor)}"
                )
            return
        if "[" in tipo or "<" in tipo:
            return  # tipos compostos (Int[], Array<Int>) ainda nao sao verificados
        # Sem valor, o tipo pode ser de classe declarada mais adiante.
        classe = self._buscar_classe(tipo, ambiente)
        if classe is None and tipo == "Funcao":
            if not isinstance(valor, FuncaoValor):
                raise GuruDevError(
                    f"tipo incompativel: {contexto} e Funcao, "
                    f"recebeu {_nome_tipo(valor)}"
                )
            return
        if classe is None:
            raise GuruDevError(f"tipo '{tipo}' nao existe: {contexto}")
        if not self._eh_instancia_de(valor, classe):
            raise GuruDevError(
                f"tipo incompativel: {contexto} e {tipo}, "
                f"recebeu {_nome_tipo(valor)}"
            )

    def _chamar_metodo(self, inst, fn, args, dona):
        """Executa um metodo com this/isto ligados a instancia.

        'isto' e apenas o nome em portugues para o mesmo objeto: ambos
        os nomes apontam para a mesma Instancia. `dona` e a classe que
        declarou o metodo: vale o ambiente dela, e `super` parte dela.
        """
        amb_def = dona["__ambiente__"]
        call_env = Ambiente(pai=amb_def)
        call_env.metodo_de = (inst, dona)
        call_env.decl("this", inst)
        call_env.decl("isto", inst)
        return self._executar_funcao(fn, call_env, args, amb_def)

    def _chamar_super(self, nome, argumentos):
        """super.nome(...): o metodo da classe mae, na mesma instancia."""
        inst, dona = self._metodo_atual()
        if dona is None or dona["__mae__"] is None:
            raise GuruDevError("'super' so vale em metodo de classe com 'extends'")
        fn, dona_da_mae = dona["__mae__"].metodo(nome)
        if fn is None:
            raise GuruDevError(
                f"metodo '{nome}' nao existe na classe mae "
                f"'{dona['__mae__']['__name__']}'"
            )
        args = [self._e(a) for a in argumentos]
        return self._chamar_metodo(inst, fn, args, dona_da_mae)

    def _metodo_atual(self):
        """(instancia, classe dona) do metodo em execucao, ou (None, None)."""
        amb = self.env
        while amb is not None:
            if amb.metodo_de is not None:
                return amb.metodo_de
            amb = amb.pai
        return None, None

    def _eh_super(self, objeto):
        """True para a palavra super, salvo variavel do programa com o nome."""
        nome = objeto.nome if isinstance(objeto, Identificador) else objeto
        return isinstance(nome, str) and nome == "super" and not self.env.has("super")

    def _ligar_parametros(self, fn, args, call_env, amb_def):
        """Valida aridade/tipos e liga argumentos e defaults ao escopo.

        Valores padrao sao avaliados no ambiente de definicao (amb_def).
        """
        params = fn.parametros
        min_args, max_args = _aridade(fn)
        if len(args) < min_args or len(args) > max_args:
            if min_args == max_args:
                esperado = f"{max_args}"
            else:
                esperado = f"entre {min_args} e {max_args}"
            raise GuruDevError(
                f"funcao '{fn.nome}' espera {esperado} argumento(s), "
                f"recebeu {len(args)}"
            )
        for i, p in enumerate(params):
            if i < len(args):
                val = args[i]
            elif getattr(p, "valor_padrao", None) is not None:
                val = self._avaliar_em(p.valor_padrao, amb_def)
            else:
                raise GuruDevError(
                    f"funcao '{fn.nome}': parametro obrigatorio '{p.nome}' ausente"
                )
            self._verificar_tipo(
                p.tipo,
                val,
                f"parametro '{p.nome}' de '{fn.nome}'",
                permitir_nulo=False,
                ambiente=amb_def,
            )
            call_env.decl(p.nome, val, tipo=p.tipo)

    def _x_ChamadaMetodo(self, n):
        _recusar_nome_interno(n.metodo)
        if self._eh_super(n.objeto):
            return self._chamar_super(n.metodo, n.argumentos)
        if isinstance(n.objeto, Node):
            obj = self._e(n.objeto)
        else:
            obj = self.env.get(n.objeto)
        args = [self._e(a) for a in n.argumentos]
        if isinstance(obj, Modulo):
            return self._chamar_em_modulo(obj, n.metodo, args)
        if isinstance(obj, Instancia):
            fn, dona = obj.metodo(n.metodo)
            if fn is None:
                guardada = obj.atributos.get(n.metodo)
                if isinstance(guardada, FuncaoValor):
                    return self._invocar(guardada, args)
                raise GuruDevError(
                    f"metodo '{n.metodo}' nao existe na classe '{obj.classe}'"
                )
            return self._chamar_metodo(obj, fn, args, dona)
        if isinstance(obj, dict):
            fn = _membro(obj, n.metodo)
            if isinstance(fn, FuncaoValor):
                return self._invocar(fn, args)
            elif callable(fn):
                return fn(*args)
            elif n.metodo in ObjectMethods._METHODS and not isinstance(
                obj, EspacoDeClasse
            ):
                if n.metodo in ObjectMethods.MUTADORES:
                    self._recusar_imutavel(n.objeto, n)
                return ObjectMethods.dispatch(obj, n.metodo, args)
        elif isinstance(obj, str) and n.metodo in StringMethods._METHODS:
            return StringMethods.dispatch(obj, n.metodo, args)
        elif isinstance(obj, list) and n.metodo in ArrayMethods._METHODS:
            if n.metodo in ArrayMethods.MUTADORES:
                self._recusar_imutavel(n.objeto, n)
            if n.metodo in ArrayMethods.COM_FUNCAO:
                args = [self._como_chamavel(a) for a in args]
            return ArrayMethods.dispatch(obj, n.metodo, args)
        elif self.tipos_interop and isinstance(obj, self.tipos_interop):
            method = getattr(obj, n.metodo, None)
            if callable(method):
                return method(*args)
        raise GuruDevError(
            f"metodo '{n.metodo}' nao encontrado em {_descrever(n.objeto, obj)}"
        )

    # ================================================================
    # MODULOS: importar "caminho.guru" como nome;
    # ================================================================

    def _x_Importacao(self, n):
        if self.env.pai is not None:
            raise GuruDevError(
                "importar so pode aparecer no nivel do arquivo, "
                "fora de funcoes, classes e blocos de controle"
            )
        if not n.caminho.endswith(".guru"):
            raise GuruDevError(
                f"importar: esperado arquivo .guru, recebeu '{n.caminho}'"
            )
        origem = self.env.arquivo
        base = os.path.dirname(origem) if origem else os.getcwd()
        caminho = os.path.normpath(os.path.join(base, n.caminho))
        modulo = self._carregar_modulo(caminho, n.caminho, n.nome)
        self.env.decl(n.nome, modulo, freeze=True)

    def _carregar_modulo(self, caminho, como_escrito, nome):
        """Carrega o arquivo uma unica vez; o segundo importar reusa o modulo."""
        from .parser import parse_com_erros

        self.sistema.resolver(
            caminho,
            "importar",
            self.sistema.permissoes.importar,
            "permissao de importacao",
        )
        real = os.path.realpath(caminho)
        if real in self._modulos:
            return self._modulos[real]
        if real in self._carregando:
            ciclo = self._carregando[self._carregando.index(real) :] + [real]
            nomes = " -> ".join(os.path.basename(c) for c in ciclo)
            raise GuruDevError(f"importacao circular: {nomes}")
        if not os.path.isfile(caminho):
            raise GuruDevError(
                f"importar: arquivo nao encontrado: '{como_escrito}' "
                f"(procurado em '{caminho}')"
            )
        fonte = self.sistema.ler_texto(caminho, "importar")
        ast, erros = parse_com_erros(fonte)
        if erros or ast is None:
            raise _erro_de_sintaxe(caminho, erros)
        ambiente = Ambiente()
        ambiente.arquivo = caminho
        anterior = self.env
        self.env = ambiente
        self._carregando.append(real)
        try:
            self._x(ast)
        except ReturnSignal:
            raise GuruDevError(f"return fora de funcao no modulo '{como_escrito}'")
        except (BreakSignal, ContinueSignal) as sinal:
            raise GuruDevError(f"{_fora_de_laco(sinal)} no modulo '{como_escrito}'")
        finally:
            self._carregando.pop()
            self.env = anterior
        modulo = Modulo(nome, caminho, ambiente)
        self._modulos[real] = modulo
        return modulo

    def _membro_de_modulo(self, modulo, nome):
        """Variavel, funcao ou classe que o modulo declara."""
        ambiente = modulo.ambiente
        if nome not in ambiente.vars and nome not in ambiente.funcs:
            raise GuruDevError(f"modulo '{modulo.nome}' nao tem '{nome}'")
        return ambiente.valor_ou_funcao(nome)

    def _chamar_em_modulo(self, modulo, nome, args):
        """modulo.funcao(...) ou modulo.Classe(...)."""
        ambiente = modulo.ambiente
        fn = ambiente.funcao_chamavel(nome)
        if fn is not None:
            return self._invocar(fn, args)
        classe = ambiente.classes.get(nome)
        if classe is not None:
            return self._instanciar(classe, args)
        if nome in ambiente.vars:
            raise GuruDevError(
                f"'{nome}' do modulo '{modulo.nome}' nao e funcao nem classe"
            )
        raise GuruDevError(f"modulo '{modulo.nome}' nao tem '{nome}'")

    def _como_chamavel(self, valor):
        """Entrega uma FuncaoValor como funcao que a biblioteca pode chamar."""
        if not isinstance(valor, FuncaoValor):
            return valor

        def chamar(*args):
            try:
                return self._invocar(valor, list(args))
            except RecursionError:
                # sem isto, mapear() acusaria uma lista circular
                raise GuruDevError("profundidade maxima de recursao excedida")

        return chamar

    # ================================================================
    # CONTROLE DE FLUXO
    # ================================================================

    def _x_Retorno(self, n):
        raise ReturnSignal(self._e(n.valor) if n.valor else None)

    def _executar_em_escopo(self, stmts):
        old = self.env
        self.env = Ambiente(pai=old)
        try:
            for s in stmts:
                self._x(s)
        finally:
            self.env = old

    def _x_Se(self, n):
        if self._e(n.condicao):
            self._executar_em_escopo(n.corpo_verdadeiro)
        elif isinstance(n.corpo_falso, Se):
            self._x(n.corpo_falso)
        elif n.corpo_falso:
            self._executar_em_escopo(n.corpo_falso)

    def _x_Enquanto(self, n):
        while self._e(n.condicao):
            try:
                self._executar_em_escopo(n.corpo)
            except BreakSignal:
                break
            except ContinueSignal:
                continue

    def _x_Para(self, n):
        old = self.env
        self.env = Ambiente(pai=old)
        try:
            self._x(n.inicializacao)
            while self._e(n.condicao):
                try:
                    self._executar_em_escopo(n.corpo)
                    self._x(n.incremento)
                except BreakSignal:
                    break
                except ContinueSignal:
                    self._x(n.incremento)
                    continue
        finally:
            self.env = old

    def _x_ParaCada(self, n):
        if isinstance(n.iteravel, Node):
            iteravel = self._e(n.iteravel)
        else:
            iteravel = self.env.get(n.iteravel)
        if not isinstance(iteravel, (list, str, dict)) or isinstance(
            iteravel, EspacoDeClasse
        ):
            raise GuruDevError(
                f"para: {_nome_tipo(iteravel)} nao pode ser percorrido; "
                f"use Array, String ou Object{_na_linha(n)}"
            )
        old = self.env
        itens = iter(iteravel)
        while True:
            try:
                item = next(itens)
            except StopIteration:
                break
            except RuntimeError:
                raise GuruDevError(
                    f"para: o Object mudou de tamanho durante o percurso{_na_linha(n)}"
                ) from None
            self.env = Ambiente(pai=old)
            self.env.decl(n.variavel, item)
            try:
                for s in n.corpo:
                    self._x(s)
            except BreakSignal:
                break
            except ContinueSignal:
                continue
            finally:
                self.env = old

    def _x_Break(self, n):
        raise BreakSignal()

    def _x_Continue(self, n):
        raise ContinueSignal()

    # ================================================================
    # EXECUCAO SERIE / PARALELO / EM
    # ================================================================

    def _x_ExecucaoSerie(self, n):
        for stmt in n.corpo:
            self._x(stmt)

    def _x_ExecucaoParalelo(self, n):
        """Execucao sequencial provisoria de `paralelo { ... }` ate fase pos-1.0."""
        for stmt in n.corpo:
            self._x(stmt)

    def _x_ExecucaoEm(self, n):
        lang = n.linguagem.lower()
        if lang == "python":
            for stmt in n.corpo:
                self._x(stmt)
        else:
            raise GuruDevError(f"Execucao em {n.linguagem} nao suportada")

    # ================================================================
    # INTEROPERABILIDADE: SUBESCRITA
    # ================================================================

    def _x_SubescritaLinguagem(self, n):
        if self.semantic_analyzer and self.semantic_analyzer.available:
            analysis = self.semantic_analyzer.analyze_subscrita(n)
            self.subscrita_analyses.append(analysis)
        lang = (n.linguagem or "").lower()
        if lang == "python" and n.conteudo:
            if not self.allow_foreign_exec:
                self.last_subscrita_result = {
                    "__lang__": "python",
                    "__executado__": False,
                    "__skipped__": "allow_foreign_exec=False",
                }
                return
            try:
                local_vars = {}
                exec(
                    textwrap.dedent(n.conteudo), {"__builtins__": builtins}, local_vars
                )
                self.last_subscrita_result = local_vars
                for nome, valor in local_vars.items():
                    if not nome.startswith("__"):
                        self.env.decl(nome, valor)
            except Exception as e:
                self.last_subscrita_result = {
                    "__lang__": "python",
                    "__executado__": False,
                    "__error__": str(e),
                }
                raise GuruDevError(f"erro em subescrita python: {e}") from e
        else:
            self.last_subscrita_result = {
                "__lang__": n.linguagem,
                "__executado__": False,
            }

    # ================================================================
    # COMPENSACAO
    # ================================================================

    def _x_BlocoErro(self, n):
        for stmt in n.corpo:
            self._x(stmt)

    def _x_BlocoDesempenho(self, n):
        for stmt in n.corpo:
            self._x(stmt)

    def _x_BlocoAlternativa(self, n):
        for stmt in n.corpo:
            self._x(stmt)

    # ================================================================
    # PLASTICIDADE / MODULACAO
    # ================================================================

    def _x_BlocoPlastico(self, n):
        for stmt in n.corpo:
            self._x(stmt)

    def _x_BlocoModulacao(self, n):
        for alvo in n.alvos:
            self._x(alvo)

    def _x_ModulacaoAlvo(self, n):
        for stmt in n.corpo:
            self._x(stmt)

    # ================================================================
    # EXPRESSOES
    # ================================================================

    def _x_Literal(self, n):
        return n.valor

    def _x_ArrayLiteral(self, n):
        return [self._e(e) for e in n.elementos]

    def _x_ObjetoLiteral(self, n):
        objeto = {}
        for no_chave, no_valor in zip(n.chaves, n.valores):
            chave = self._e(no_chave)
            if not isinstance(chave, str):
                raise GuruDevError(
                    f"chave de objeto deve ser String, recebeu {_nome_tipo(chave)}"
                    f"{_na_linha(n)}"
                )
            objeto[chave] = self._e(no_valor)
        return objeto

    def _validar_indice(self, alvo, indice, n):
        """Confere o tipo do indice e, em listas e textos, a posicao."""
        if isinstance(alvo, (list, str)):
            tipo = _nome_tipo(alvo)
            if not isinstance(indice, int) or isinstance(indice, bool):
                raise GuruDevError(
                    f"indice de {tipo} deve ser Int, recebeu {_nome_tipo(indice)}"
                    f"{_na_linha(n)}"
                )
            if not 0 <= indice < len(alvo):
                raise GuruDevError(
                    f"indice {Builtins._repr(indice)} fora dos limites: "
                    f"{tipo} de tamanho {len(alvo)}{_na_linha(n)}"
                )
        elif isinstance(alvo, dict) and not isinstance(alvo, EspacoDeClasse):
            if not isinstance(indice, str):
                raise GuruDevError(
                    f"chave de objeto deve ser String, recebeu {_nome_tipo(indice)}"
                    f"{_na_linha(n)}"
                )
        else:
            nome = "classe" if isinstance(alvo, EspacoDeClasse) else _nome_tipo(alvo)
            raise GuruDevError(f"{nome} nao aceita acesso por indice{_na_linha(n)}")

    def _x_AcessoIndice(self, n):
        alvo = self._e(n.alvo)
        indice = self._e(n.indice)
        self._validar_indice(alvo, indice, n)
        if isinstance(alvo, dict) and indice not in alvo:
            raise GuruDevError(f"chave '{indice}' nao existe no objeto{_na_linha(n)}")
        return alvo[indice]

    def _recusar_imutavel(self, destino, n):
        """Recusa alterar um caminho (a, a[0], a.b[1].c) que parte de constante.

        Caminho que passa por chamada, como f()[0], nao parte de variavel.
        A protecao e do nome: outro nome para o mesmo valor ainda o altera.
        """
        while isinstance(destino, (AcessoIndice, AcessoPropriedade)):
            if isinstance(destino, AcessoIndice):
                destino = destino.alvo
            else:
                destino = destino.objeto
        nome = destino.nome if isinstance(destino, Identificador) else destino
        if isinstance(nome, str) and self.env.congelada(nome):
            raise GuruDevError(f"'{nome}' e constante e nao pode mudar{_na_linha(n)}")

    def _x_AtribuicaoIndice(self, n):
        self._recusar_imutavel(n.alvo, n)
        alvo = self._e(n.alvo)
        indice = self._e(n.indice)
        self._validar_indice(alvo, indice, n)
        if isinstance(alvo, str):
            raise GuruDevError(f"String nao pode ser alterada por indice{_na_linha(n)}")
        alvo[indice] = self._e(n.valor)

    def _x_Identificador(self, n):
        if self.env.has(n.nome) or self.env.get_func(n.nome):
            return self.env.valor_ou_funcao(n.nome)
        if n.nome in CONSTANTES:
            return CONSTANTES[n.nome]
        if n.nome in self.nativas:
            return FuncaoValor(n.nome, nativa=self.nativas[n.nome])
        return self.env.get(n.nome)

    def _x_OperacaoBinaria(self, n):
        op = n.operador
        if op == "&&":
            left = self._e(n.esquerda)
            if not left:
                return False
            return bool(self._e(n.direita))
        if op == "||":
            left = self._e(n.esquerda)
            if left:
                return True
            return bool(self._e(n.direita))
        left = self._e(n.esquerda)
        right = self._e(n.direita)
        lineno = getattr(n, "lineno", 0)
        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return Builtins._repr(left) + Builtins._repr(right)
            if _eh_numero(left) and _eh_numero(right):
                return left + right
            if isinstance(left, list) and isinstance(right, list):
                return list(left) + list(right)
            raise _erro_operador(op, left, right, lineno=lineno)
        if op in ("-", "*", "/", "%"):
            if not (_eh_numero(left) and _eh_numero(right)):
                raise _erro_operador(op, left, right, lineno=lineno)
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if right == 0:
                sufixo = f" (linha {lineno})" if lineno else ""
                raise GuruDevError(f"divisao por zero{sufixo}")
            if op == "/":
                return left / right
            return left % right
        if op == "==":
            return _iguais(left, right)
        if op == "!=":
            return not _iguais(left, right)
        if op in ("<", ">", "<=", ">="):
            mesmos_tipos = (_eh_numero(left) and _eh_numero(right)) or (
                isinstance(left, str) and isinstance(right, str)
            )
            if not mesmos_tipos:
                raise _erro_operador(op, left, right, lineno=lineno)
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            return left >= right
        raise GuruDevError(f"operador desconhecido: {op}")

    def _x_OperacaoUnaria(self, n):
        val = self._e(n.operando)
        lineno = getattr(n, "lineno", 0)
        if n.operador == "-":
            if not _eh_numero(val):
                raise _erro_operador("-", val, lineno=lineno)
            return -val
        if n.operador == "!":
            return not val
        raise GuruDevError(f"operador unario desconhecido: {n.operador}")

    def _x_AcessoPropriedade(self, n):
        _recusar_nome_interno(n.propriedade)
        if self._eh_super(n.objeto):
            raise GuruDevError(
                f"'super' so chama metodos: use this.{n.propriedade} para o atributo"
            )
        if isinstance(n.objeto, Node):
            obj = self._e(n.objeto)
        else:
            obj = self.env.get(n.objeto)
        if isinstance(obj, Instancia):
            if n.propriedade not in obj.atributos:
                raise GuruDevError(
                    f"atributo '{n.propriedade}' nao existe em '{obj.classe}'"
                )
            return obj.atributos[n.propriedade]
        if isinstance(obj, Modulo):
            return self._membro_de_modulo(obj, n.propriedade)
        if isinstance(obj, dict):
            return _membro(obj, n.propriedade)
        if self.tipos_interop and isinstance(obj, self.tipos_interop):
            return getattr(obj, n.propriedade, None)
        # Fora da linguagem e da allowlist: None, como antes, sem consultar
        # o Python.
        return None

    # ================================================================
    # QUANTUM DISPATCH — Protocolo Semantico Classico-Quantico
    # ================================================================

    def dispatch_quantico(
        self, operacao, perfil=None, nome=None, n_qubits=2, shots=1024
    ):
        """
        Despacha uma operacao quantica via protocolo GuruDev.

        GuruDev NAO executa computacao quantica real — e o protocolo semantico
        que governa a interface classico-quantica. Este metodo:
        1. Verifica contencao constitucional (AUSENTES_QUANTICO)
        2. Classifica a delegacao via rho1-rho6
        3. Gera QuantumResult probabilistico simulado

        Args:
            operacao: Nome da operacao quantica
            perfil: Perfil hexarrelacional [rho1..rho6] (opcional)
            nome: Nome da linguagem/algoritmo para lookup (opcional)
            n_qubits: Numero de qubits para simulacao (default 2)
            shots: Numero de medicoes simuladas (default 1024)

        Returns:
            QuantumResult com distribuicao probabilistica
        """
        from .quantum_result import QuantumResult

        # 1. Verificar contencao constitucional
        if self._quantum_interface_available:
            contencao = self._qi_verificar(operacao)
            if not contencao.contida:
                qr = QuantumResult.error(
                    mensagem=contencao.justificativa,
                    operacao=operacao,
                )
                qr.metadata["limite_constitucional"] = contencao.limite_constitucional
                self.quantum_results.append(qr)
                return qr

        # 2. Classificar delegacao
        delegacao_tipo = "conservacao"  # default
        rho_perfil = perfil or [0.5, 0.5, 0.5, 0.5, 0.5, 0.5]

        if self._quantum_interface_available:
            if perfil:
                resultado = self._qi_classificar(rho_perfil, nome=nome or operacao)
                delegacao_tipo = resultado.tipo.value
                rho_perfil = resultado.perfil
            elif nome:
                resultado = self._qi_classificar_nome(nome)
                if resultado:
                    delegacao_tipo = resultado.tipo.value
                    rho_perfil = resultado.perfil

        # 3. Gerar resultado probabilistico simulado
        qr = QuantumResult.simulate(
            n_qubits=n_qubits,
            delegacao_tipo=delegacao_tipo,
            operacao=operacao,
            perfil_rho=rho_perfil,
            shots=shots,
        )
        qr.metadata["delegacao_classificada"] = True

        self.quantum_results.append(qr)
        return qr

    def verificar_contencao_quantica(self, operacao):
        """
        Verifica se uma operacao quantica esta contida no protocolo.

        Args:
            operacao: Nome da operacao a verificar

        Returns:
            Dict com 'contida', 'categoria', 'justificativa' ou None
            se interface indisponivel
        """
        if not self._quantum_interface_available:
            return None
        r = self._qi_verificar(operacao)
        return {
            "contida": r.contida,
            "categoria": r.categoria,
            "justificativa": r.justificativa,
            "limite_constitucional": r.limite_constitucional,
        }
