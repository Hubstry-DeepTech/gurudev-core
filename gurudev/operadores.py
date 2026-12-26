"""
GuruDev — regras dos operadores e do acesso por indice.

Modulo unico para o interpretador e para a GVM: as duas execucoes aplicam
as mesmas regras e produzem as mesmas mensagens de erro.
"""

from .erros import GuruDevError
from .instancia import EspacoDeClasse, FuncaoValor, Instancia, Modulo
from .nativas import Builtins, _iguais

# Tipos primitivos conferidos em variaveis, parametros, retornos e atributos.
# bool fica fora de Int/Float porque, em Python, bool herda de int.
TIPOS_MULTIMODAIS = frozenset(
    {"Formula", "Temporal", "Imagem", "Audio", "Video", "Tabela", "Grafo"}
)


def eh_numero(v) -> bool:
    """Retorna True se v for Int ou Float, excluindo Bool."""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def nome_tipo(v) -> str:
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


def sufixo_linha(lineno) -> str:
    return f" (linha {lineno})" if lineno else ""


def erro_operador(op, *valores, lineno=0) -> GuruDevError:
    """Cria GuruDevError descritivo com operador, tipos e linha."""
    tipos = " e ".join(nome_tipo(v) for v in valores)
    return GuruDevError(
        f"operador '{op}' nao suportado para {tipos}{sufixo_linha(lineno)}"
    )


def binario(op, left, right, lineno=0):
    """Aplica um operador binario (exceto && e ||, que param cedo)."""
    if op == "+":
        if isinstance(left, str) or isinstance(right, str):
            return Builtins._repr(left) + Builtins._repr(right)
        if eh_numero(left) and eh_numero(right):
            return left + right
        if isinstance(left, list) and isinstance(right, list):
            return list(left) + list(right)
        raise erro_operador(op, left, right, lineno=lineno)
    if op in ("-", "*", "/", "%"):
        if not (eh_numero(left) and eh_numero(right)):
            raise erro_operador(op, left, right, lineno=lineno)
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if right == 0:
            raise GuruDevError(f"divisao por zero{sufixo_linha(lineno)}")
        if op == "/":
            return left / right
        return left % right
    if op == "==":
        return _iguais(left, right)
    if op == "!=":
        return not _iguais(left, right)
    if op in ("<", ">", "<=", ">="):
        mesmos_tipos = (eh_numero(left) and eh_numero(right)) or (
            isinstance(left, str) and isinstance(right, str)
        )
        if not mesmos_tipos:
            raise erro_operador(op, left, right, lineno=lineno)
        if op == "<":
            return left < right
        if op == ">":
            return left > right
        if op == "<=":
            return left <= right
        return left >= right
    raise GuruDevError(f"operador desconhecido: {op}")


def unario(op, val, lineno=0):
    """Aplica um operador unario."""
    if op == "-":
        if not eh_numero(val):
            raise erro_operador("-", val, lineno=lineno)
        return -val
    if op == "!":
        return not val
    raise GuruDevError(f"operador unario desconhecido: {op}")


def validar_indice(alvo, indice, lineno=0):
    """Confere o tipo do indice e, em listas e textos, a posicao."""
    if isinstance(alvo, (list, str)):
        tipo = nome_tipo(alvo)
        if not isinstance(indice, int) or isinstance(indice, bool):
            raise GuruDevError(
                f"indice de {tipo} deve ser Int, recebeu {nome_tipo(indice)}"
                f"{sufixo_linha(lineno)}"
            )
        if not 0 <= indice < len(alvo):
            raise GuruDevError(
                f"indice {Builtins._repr(indice)} fora dos limites: "
                f"{tipo} de tamanho {len(alvo)}{sufixo_linha(lineno)}"
            )
    elif isinstance(alvo, dict) and not isinstance(alvo, EspacoDeClasse):
        if not isinstance(indice, str):
            raise GuruDevError(
                f"chave de objeto deve ser String, recebeu {nome_tipo(indice)}"
                f"{sufixo_linha(lineno)}"
            )
    else:
        nome = "classe" if isinstance(alvo, EspacoDeClasse) else nome_tipo(alvo)
        raise GuruDevError(f"{nome} nao aceita acesso por indice{sufixo_linha(lineno)}")


def obter_indice(alvo, indice, lineno=0):
    """Valor de alvo[indice], com as conferencias da linguagem."""
    validar_indice(alvo, indice, lineno)
    if isinstance(alvo, dict) and indice not in alvo:
        raise GuruDevError(
            f"chave '{indice}' nao existe no objeto{sufixo_linha(lineno)}"
        )
    return alvo[indice]


def recusar_texto_por_indice(alvo, lineno=0):
    if isinstance(alvo, str):
        raise GuruDevError(
            f"String nao pode ser alterada por indice{sufixo_linha(lineno)}"
        )


def atribuir_indice(alvo, indice, valor, lineno=0):
    """alvo[indice] = valor. A posicao e conferida de novo: calcular o valor
    pode ter mudado o tamanho da lista."""
    validar_indice(alvo, indice, lineno)
    recusar_texto_por_indice(alvo, lineno)
    alvo[indice] = valor


TIPOS_VERIFICADOS = {
    "String": lambda v: isinstance(v, str),
    "Int": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "Float": eh_numero,
    "Bool": lambda v: isinstance(v, bool),
    "Array": lambda v: isinstance(v, list),
}


def verificar_tipo(
    tipo, valor, contexto, permitir_nulo=True, buscar_classe=None, ambiente=None
):
    """Valida valor contra o tipo declarado (primitivos, Object, Void, classes).

    `buscar_classe(tipo, ambiente)` devolve a classe de usuario com esse nome,
    ou None. Sem ela (maquina virtual v0.1), nenhum nome e classe.
    """
    if not tipo:
        return
    if tipo in TIPOS_MULTIMODAIS:
        raise GuruDevError(f"tipo multimodal '{tipo}' ainda nao implementado")
    if tipo == "Object":
        return
    if tipo == "Void":
        if valor is not None:
            raise GuruDevError(
                f"tipo incompativel: {contexto} e Void, recebeu {nome_tipo(valor)}"
            )
        return
    if valor is None:
        if permitir_nulo:
            return
        raise GuruDevError(f"tipo incompativel: {contexto} e {tipo}, recebeu Void")
    verificador = TIPOS_VERIFICADOS.get(tipo)
    if verificador is not None:
        if not verificador(valor):
            raise GuruDevError(
                f"tipo incompativel: {contexto} e {tipo}, "
                f"recebeu {nome_tipo(valor)}"
            )
        return
    if "[" in tipo or "<" in tipo:
        return  # tipos compostos (Int[], Array<Int>) ainda nao sao verificados
    # Sem valor, o tipo pode ser de classe declarada mais adiante.
    classe = buscar_classe(tipo, ambiente) if buscar_classe is not None else None
    if classe is None and tipo == "Funcao":
        if not isinstance(valor, FuncaoValor):
            raise GuruDevError(
                f"tipo incompativel: {contexto} e Funcao, "
                f"recebeu {nome_tipo(valor)}"
            )
        return
    if classe is None:
        raise GuruDevError(f"tipo '{tipo}' nao existe: {contexto}")
    if not (isinstance(valor, Instancia) and valor.definicao.eh(classe)):
        raise GuruDevError(
            f"tipo incompativel: {contexto} e {tipo}, recebeu {nome_tipo(valor)}"
        )
