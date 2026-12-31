"""
GuruDev — funcoes nativas e metodos de String/Array.

Recuperado do commit 907104d (v15-v18), que existia antes da reescrita
do interpretador em baac865. Mantido em modulo proprio para ser
acrescentado ao interpretador atual sem alterar sua estrutura.
"""

import functools
import hashlib
import json
import math
import re
import sys
from typing import Any, Dict

from .erros import GuruDevError, eh_defeito_interno, estouro_de_recursao
from .instancia import EspacoDeClasse, FuncaoValor, Instancia

# Tamanho maximo do texto criado por String.repetir().
MAX_TEXTO_REPETIDO = 1_000_000

# Limite de ler_entrada_toda(), em bytes UTF-8: o mesmo de ler_arquivo().
MAX_BYTES_ENTRADA = 64 * 1024 * 1024
_BLOCO_ENTRADA = 1024 * 1024  # caracteres lidos por vez

# Maximo de casas decimais em formatar_numero().
MAX_CASAS = 20

# Texto aceito por eh_numero(): sinal opcional, algarismos de 0 a 9 e, se
# houver ponto, algarismos dos dois lados. E um subconjunto do que
# converter_float() aceita.
_TEXTO_NUMERICO = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")


def _iguais(a, b) -> bool:
    """Igualdade estrita entre Bool e numeros (True == 1 e False)."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_iguais(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_iguais(a[k], b[k]) for k in a)
    return a == b


def _constante_json_invalida(nome):
    """Infinity, -Infinity e NaN nao fazem parte do JSON."""
    raise GuruDevError(f"de_json(): '{nome}' nao e JSON valido")


def _posicao(lista, item):
    """Posicao do primeiro valor igual pela regra da linguagem, ou -1."""
    for i, valor in enumerate(lista):
        if valor is item or _iguais(valor, item):
            return i
    return -1


def _mostrar_interno(valor, abertos=()):
    """Texto de um valor dentro de lista, objeto ou instancia."""
    if valor is None or isinstance(valor, bool):
        return Builtins._repr(valor)
    if isinstance(valor, EspacoDeClasse):
        return f"<classe {valor['__name__']}>"
    if not isinstance(valor, (list, dict, Instancia)):
        return repr(valor)
    if id(valor) in abertos:
        return "..."  # estrutura que contem a si mesma
    abertos = (*abertos, id(valor))
    if isinstance(valor, list):
        return "[" + ", ".join(_mostrar_interno(v, abertos) for v in valor) + "]"
    if isinstance(valor, dict):
        pares = (f"{k!r}: {_mostrar_interno(v, abertos)}" for k, v in valor.items())
        return "{" + ", ".join(pares) + "}"
    pares = (f"{k}={_mostrar_interno(v, abertos)}" for k, v in valor.atributos.items())
    return f"<{valor.classe} {{{', '.join(pares)}}}>"


# ============================================================
# VALIDACAO DE ARGUMENTOS
# ============================================================


def _eh_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _eh_numero(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# Tipos aceitos nas assinaturas. Bool nunca conta como numero.
_TIPOS_ARGUMENTO = {
    "qualquer": lambda v: True,
    "Int": _eh_int,
    "Int ou nulo": lambda v: v is None or _eh_int(v),
    "numero": _eh_numero,
    "String": lambda v: isinstance(v, str),
    "Int, Float, Bool ou String": lambda v: isinstance(v, (int, float, str)),
    "String, Array ou Object": lambda v: isinstance(v, (str, list, dict)),
    "funcao": callable,
}


def _assinatura(
    nome, *tipos, opcionais=0, variavel=False, receptor=False, estrita=False
):
    """Valida quantidade e tipos dos argumentos antes de executar a nativa.

    `opcionais` conta os ultimos parametros que podem faltar; `variavel`
    aceita qualquer quantidade; `receptor` indica metodo de String/Array,
    cujo primeiro valor e o proprio objeto. Falha do Python que ainda ocorra
    na execucao vira GuruDevError. A excecao e o defeito interno ocorrido
    dentro de uma funcao do programa que a nativa chamou: esse segue como esta.

    Com `estrita`, a nativa responde por todos os erros de argumento com
    GuruDevError propria. Excecao do Python que saia dela e defeito interno
    e segue como esta: `tentar`/`capturar` nao a captura.
    """
    maximo = len(tipos)
    minimo = maximo - opcionais

    def decorador(fn):
        @functools.wraps(fn)
        def nativa(*valores):
            args = valores[1:] if receptor else valores
            if not variavel and not minimo <= len(args) <= maximo:
                esperado = (
                    str(maximo) if minimo == maximo else f"entre {minimo} e {maximo}"
                )
                raise GuruDevError(
                    f"{nome}() espera {esperado} argumento(s), recebeu {len(args)}"
                )
            for i, (tipo, valor) in enumerate(zip(tipos, args), start=1):
                if not _TIPOS_ARGUMENTO[tipo](valor):
                    raise GuruDevError(
                        f"{nome}() espera {tipo} no argumento {i}, "
                        f"recebeu {Builtins.tipo_de(valor)}"
                    )
            try:
                return fn(*valores)
            # "from e" guarda a causa no erro (__cause__) para quem investiga,
            # sem mostra-la na mensagem ao usuario.
            except (OverflowError, MemoryError) as e:
                if estrita or eh_defeito_interno(e):
                    raise
                raise GuruDevError(f"{nome}(): valor grande demais") from e
            except RecursionError as e:
                raise estouro_de_recursao(
                    f"{nome}(): estrutura circular ou profunda demais"
                ) from e
            except (TypeError, ValueError, ArithmeticError) as e:
                if estrita or eh_defeito_interno(e):
                    raise
                raise GuruDevError(f"{nome}(): argumento invalido") from e

        return nativa

    return decorador


def _exigir_comparaveis(nome, valores):
    """Ordenacao so e definida entre numeros ou entre textos."""
    if all(_eh_numero(v) for v in valores) or all(isinstance(v, str) for v in valores):
        return
    raise GuruDevError(f"{nome}() exige apenas numeros ou apenas textos")


def _extremo(nome, escolher):
    """maximo/minimo: recebe uma lista (ou texto) ou dois ou mais valores."""

    @_assinatura(nome, variavel=True)
    def nativa(*args):
        if len(args) == 1 and isinstance(args[0], (list, str)):
            valores = args[0]
            if not valores:
                raise GuruDevError(f"{nome}() de lista ou texto vazio")
        elif len(args) >= 2:
            valores = args
        else:
            raise GuruDevError(f"{nome}() espera uma lista ou dois ou mais valores")
        _exigir_comparaveis(nome, valores)
        return escolher(valores)

    return nativa


# ============================================================
# FUNCOES NATIVAS
# ============================================================


class Builtins:
    """
    Funcoes nativas do GuruDev.
    Registradas automaticamente no escopo global.
    """

    @staticmethod
    @_assinatura("escrever", variavel=True)
    def escrever(*args) -> None:
        """escrever(...) — imprime no stdout."""
        partes = [Builtins._repr(a) for a in args]
        print(" ".join(partes))
        return None

    @staticmethod
    @_assinatura("imprimir", variavel=True)
    def imprimir(*args) -> None:
        """imprimir(...) — o mesmo que escrever: ambas quebram a linha no fim."""
        return Builtins.escrever(*args)

    @staticmethod
    @_assinatura("escrever_erro", variavel=True, estrita=True)
    def escrever_erro(*args) -> None:
        """escrever_erro(...) — como escrever, mas na saida de erro (stderr).

        Esvazia antes a saida padrao: quando as duas vao para o mesmo destino,
        as linhas aparecem na ordem em que o programa as escreveu.
        """
        partes = [Builtins._repr(a) for a in args]
        fluxo = sys.stderr
        if fluxo is None:  # processo sem saida de erro: nada a escrever
            return None
        if sys.stdout is not None:
            sys.stdout.flush()
        try:
            print(" ".join(partes), file=fluxo, flush=True)
        except UnicodeEncodeError:
            raise GuruDevError(
                "escrever_erro(): a saida de erro nao aceita um caractere do texto"
            ) from None
        return None

    @staticmethod
    @_assinatura("tipo_de", "qualquer")
    def tipo_de(valor) -> str:
        """tipo_de(valor) — retorna o tipo do valor como string."""
        if valor is None:
            return "Void"
        if isinstance(valor, bool):
            return "Bool"
        if isinstance(valor, int):
            return "Int"
        if isinstance(valor, float):
            return "Float"
        if isinstance(valor, str):
            return "String"
        if isinstance(valor, list):
            return "Array"
        if isinstance(valor, Instancia):
            return valor.classe
        if isinstance(valor, FuncaoValor):
            return "Funcao"
        if isinstance(valor, dict):
            return "Object"
        return type(valor).__name__

    @staticmethod
    @_assinatura("hash", "qualquer")
    def hash_guru(valor) -> str:
        """hash(valor) — retorna hash SHA-256 do valor."""
        texto = Builtins._repr(valor)
        return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]

    @staticmethod
    @_assinatura("tamanho", "String, Array ou Object")
    def tamanho(valor) -> int:
        """tamanho(valor) — retorna o tamanho."""
        return len(valor)

    @staticmethod
    @_assinatura("converter_int", "Int, Float, Bool ou String")
    def converter_int(valor) -> int:
        try:
            return int(valor)
        except ValueError:
            texto = Builtins._repr(valor)[:40]
            raise GuruDevError(
                f"converter_int(): '{texto}' nao pode virar Int"
            ) from None

    @staticmethod
    @_assinatura("converter_float", "Int, Float, Bool ou String")
    def converter_float(valor) -> float:
        try:
            return float(valor)
        except ValueError:
            texto = Builtins._repr(valor)[:40]
            raise GuruDevError(
                f"converter_float(): '{texto}' nao pode virar Float"
            ) from None

    @staticmethod
    @_assinatura("converter_string", "qualquer")
    def converter_string(valor) -> str:
        if isinstance(valor, float):
            return str(valor)  # 2.0 continua "2.0"
        return Builtins._repr(valor)

    @staticmethod
    @_assinatura("converter_bool", "qualquer")
    def converter_bool(valor) -> bool:
        return bool(valor)

    @staticmethod
    @_assinatura("ler_entrada")
    def ler_entrada() -> str:
        try:
            return input()
        except EOFError:
            raise GuruDevError("ler_entrada(): fim da entrada") from None

    @staticmethod
    @_assinatura("ler_entrada_toda", estrita=True)
    def ler_entrada_toda() -> str:
        """ler_entrada_toda() — o que resta da entrada padrao, ate o fim.

        Devolve texto vazio quando a entrada ja acabou (ou nao existe).
        """
        entrada = sys.stdin
        if entrada is None:
            return ""
        fora_da_codificacao = (
            "ler_entrada_toda(): a entrada nao esta na codificacao esperada"
        )
        partes, total = [], 0
        while True:
            # so a leitura: defeito no resto do laco nao e falha de leitura
            try:
                pedaco = entrada.read(_BLOCO_ENTRADA)
            except UnicodeDecodeError:
                raise GuruDevError(fora_da_codificacao) from None
            except (OSError, ValueError):
                raise GuruDevError(
                    "ler_entrada_toda(): nao foi possivel ler a entrada"
                ) from None
            if not pedaco:
                break
            # O Python pode entregar byte invalido como substituto isolado
            # (surrogateescape), sem acusar erro na leitura; a codificacao
            # estrita o recusa aqui.
            try:
                total += len(pedaco.encode("utf-8"))
            except UnicodeEncodeError:
                raise GuruDevError(fora_da_codificacao) from None
            if total > MAX_BYTES_ENTRADA:
                raise GuruDevError(
                    f"ler_entrada_toda(): a entrada passa de {MAX_BYTES_ENTRADA} bytes"
                )
            partes.append(pedaco)
        return "".join(partes)

    @staticmethod
    @_assinatura("para_json", "qualquer")
    def para_json(valor) -> str:
        try:
            return json.dumps(
                Builtins._to_json_serializable(valor),
                ensure_ascii=False,
                indent=2,
                allow_nan=False,
            )
        except TypeError:
            raise GuruDevError(
                "para_json(): ha valor que nao pode ser convertido para JSON"
            ) from None
        except ValueError as e:
            if "Circular" in str(e):
                raise
            # Infinity e NaN nao existem em JSON
            raise GuruDevError(
                "para_json(): numero infinito ou indefinido nao tem "
                "representacao em JSON"
            ) from None

    @staticmethod
    @_assinatura("de_json", "String")
    def de_json(texto: str):
        try:
            return json.loads(texto, parse_constant=_constante_json_invalida)
        except json.JSONDecodeError as e:
            raise GuruDevError(
                f"de_json(): JSON invalido na linha {e.lineno}, coluna {e.colno}"
            ) from None

    @staticmethod
    @_assinatura("randint", "Int", "Int")
    def randint(inicio: int, fim: int) -> int:
        import random

        if inicio > fim:
            raise GuruDevError("randint(): o inicio deve ser menor ou igual ao fim")
        return random.randint(inicio, fim)

    @staticmethod
    @_assinatura("raiz", "numero", "numero", opcionais=1)
    def raiz(valor, indice: float = 2.0) -> float:
        if indice == 0:
            raise GuruDevError("raiz(): o indice nao pode ser zero")
        if valor == 0 and indice < 0:
            raise GuruDevError("raiz(): zero nao tem raiz de indice negativo")
        if valor < 0:
            if indice % 2 != 1:
                raise GuruDevError(
                    "raiz() de numero negativo exige indice inteiro impar"
                )
            return -((-valor) ** (1.0 / indice))
        return valor ** (1.0 / indice)

    @staticmethod
    @_assinatura("absoluto", "numero")
    def absoluto(valor) -> float:
        return abs(valor)

    @staticmethod
    @_assinatura("arredondar", "numero", "Int", opcionais=1)
    def arredondar(valor, casas: int = 0) -> float:
        return float(round(valor, casas))

    @staticmethod
    @_assinatura("teto", "numero")
    def teto(valor) -> int:
        """teto(valor) — menor inteiro maior ou igual ao valor."""
        return math.ceil(valor)

    @staticmethod
    @_assinatura("piso", "numero")
    def piso(valor) -> int:
        """piso(valor) — maior inteiro menor ou igual ao valor."""
        return math.floor(valor)

    @staticmethod
    @_assinatura("div_inteira", "Int", "Int", estrita=True)
    def div_inteira(a: int, b: int) -> int:
        """div_inteira(a, b) — quociente inteiro, arredondado para baixo.

        So aceita Int e faz a conta com inteiros, sem passar por Float: o
        resultado e exato para qualquer tamanho. -7 por 3 da -3.
        """
        if b == 0:
            raise GuruDevError("div_inteira(): divisao por zero")
        return a // b

    @staticmethod
    @_assinatura("formatar_numero", "numero", "Int", estrita=True)
    def formatar_numero(valor, casas: int) -> str:
        """formatar_numero(n, casas) — texto com `casas` casas decimais.

        Float segue o arredondamento de format(n, ".2f") do Python, feito
        sobre o valor binario guardado: 2.675 vira "2.67". Int e escrito
        exato, sem passar por Float.
        """
        if not 0 <= casas <= MAX_CASAS:
            raise GuruDevError(
                f"formatar_numero(): as casas devem ficar entre 0 e {MAX_CASAS}"
            )
        if isinstance(valor, int):
            inteiro = Builtins._repr(valor)
            return inteiro + "." + "0" * casas if casas else inteiro
        return format(valor, f".{casas}f")

    @staticmethod
    @_assinatura("eh_numero", "String", estrita=True)
    def eh_numero(texto: str) -> bool:
        """eh_numero(texto) — verdadeiro para "12", "-3", "+4" e "2.50".

        Tudo o que e aceito aqui e aceito por converter_float(). Nao aceita
        espacos, virgula decimal, expoente, "inf", "nan", ".5" nem "5.".
        """
        return _TEXTO_NUMERICO.fullmatch(texto) is not None

    @staticmethod
    @_assinatura("seno", "numero")
    def seno(valor) -> float:
        return math.sin(valor)

    @staticmethod
    @_assinatura("cosseno", "numero")
    def cosseno(valor) -> float:
        return math.cos(valor)

    @staticmethod
    @_assinatura("tangente", "numero")
    def tangente(valor) -> float:
        return math.tan(valor)

    @staticmethod
    @_assinatura("logaritmo", "numero", "numero", opcionais=1)
    def logaritmo(valor, base=math.e) -> float:
        """logaritmo(valor, base) — natural quando a base e omitida."""
        if valor <= 0:
            raise GuruDevError("logaritmo() exige valor maior que zero")
        if base <= 0 or base == 1:
            raise GuruDevError("logaritmo() exige base positiva e diferente de 1")
        return math.log(valor) if base == math.e else math.log(valor, base)

    @staticmethod
    @_assinatura("potencia", "numero", "numero")
    def potencia(base, expoente) -> float:
        return math.pow(base, expoente)

    # --- Helpers internos ---

    @staticmethod
    def _repr(valor) -> str:
        """Representacao para impressao."""
        if valor is None:
            return "nulo"
        if isinstance(valor, bool):
            return "verdadeiro" if valor else "falso"
        if isinstance(valor, str):
            return valor
        try:
            if isinstance(valor, float) and valor.is_integer():
                return str(int(valor))
            return _mostrar_interno(valor)
        except ValueError:
            # o Python limita a conversao de inteiros com milhares de digitos
            raise GuruDevError("numero grande demais para exibir") from None

    @staticmethod
    def _to_json_serializable(valor):
        if isinstance(valor, list):
            return [Builtins._to_json_serializable(v) for v in valor]
        if isinstance(valor, dict):
            return {k: Builtins._to_json_serializable(v) for k, v in valor.items()}
        if isinstance(valor, Instancia):
            objeto = {"__classe__": valor.classe}
            for nome, v in valor.atributos.items():
                objeto.setdefault(nome, Builtins._to_json_serializable(v))
            return objeto
        return valor

    @staticmethod
    def registro() -> Dict[str, Any]:
        """Retorna dicionario com todas as builtins prontas para registro."""
        return {
            "escrever": Builtins.escrever,
            "imprimir": Builtins.imprimir,
            "escrever_erro": Builtins.escrever_erro,
            "tipo_de": Builtins.tipo_de,
            "hash": Builtins.hash_guru,
            "tamanho": Builtins.tamanho,
            "converter_int": Builtins.converter_int,
            "converter_float": Builtins.converter_float,
            "converter_string": Builtins.converter_string,
            "converter_bool": Builtins.converter_bool,
            "ler_entrada": Builtins.ler_entrada,
            "ler_entrada_toda": Builtins.ler_entrada_toda,
            "para_json": Builtins.para_json,
            "de_json": Builtins.de_json,
            "randint": Builtins.randint,
            "raiz": Builtins.raiz,
            "absoluto": Builtins.absoluto,
            "arredondar": Builtins.arredondar,
            "teto": Builtins.teto,
            "piso": Builtins.piso,
            "div_inteira": Builtins.div_inteira,
            "formatar_numero": Builtins.formatar_numero,
            "eh_numero": Builtins.eh_numero,
            "seno": Builtins.seno,
            "cosseno": Builtins.cosseno,
            "tangente": Builtins.tangente,
            "logaritmo": Builtins.logaritmo,
            "potencia": Builtins.potencia,
            "pi": math.pi,
            "euler": math.e,
            "maximo": _extremo("maximo", max),
            "minimo": _extremo("minimo", min),
        }


# ============================================================
# 4. STRING METHOD DISPATCHER
# ============================================================


class StringMethods:
    """Dispatch de metodos de string em GuruDev."""

    _METHODS = {}

    @classmethod
    def dispatch(cls, obj_str: str, metodo: str, args: list) -> Any:
        handler = cls._METHODS.get(metodo)
        if handler:
            return handler(obj_str, *args)
        raise GuruDevError(f"metodo '{metodo}' nao existe em String")

    @classmethod
    def register(cls, name, *tipos, opcionais=0):
        def decorator(fn):
            cls._METHODS[name] = _assinatura(
                name, *tipos, opcionais=opcionais, receptor=True
            )(fn)
            return fn

        return decorator


# Register all string methods


@StringMethods.register("tamanho")
def _str_tamanho(s: str) -> int:
    return len(s)


@StringMethods.register("length")
def _str_length(s: str) -> int:
    return len(s)


@StringMethods.register("maiusculo")
def _str_maiusculo(s: str) -> str:
    return s.upper()


@StringMethods.register("minusculo")
def _str_minusculo(s: str) -> str:
    return s.lower()


@StringMethods.register("dividir", "String", opcionais=1)
def _str_dividir(s: str, sep: str = " ") -> list:
    if not sep:
        raise GuruDevError("dividir(): o separador nao pode ser vazio")
    return s.split(sep)


@StringMethods.register("substring", "Int", "Int ou nulo", opcionais=1)
def _str_substring(s: str, inicio: int, fim: int = -1) -> str:
    if fim == -1 or fim is None:
        return s[inicio:]
    return s[inicio:fim]


@StringMethods.register("trim")
def _str_trim(s: str) -> str:
    return s.strip()


@StringMethods.register("contem", "String")
def _str_contem(s: str, sub: str) -> bool:
    return sub in s


@StringMethods.register("substituir", "String", "String")
def _str_substituir(s: str, antigo: str, novo: str) -> str:
    return s.replace(antigo, novo)


@StringMethods.register("indice", "String")
def _str_indice(s: str, sub: str) -> int:
    return s.find(sub)


@StringMethods.register("repetir", "Int")
def _str_repetir(s: str, n: int) -> str:
    if n < 0:
        raise GuruDevError("repetir(): a quantidade nao pode ser negativa")
    if len(s) * n > MAX_TEXTO_REPETIDO:
        raise GuruDevError(
            f"repetir(): o resultado passaria de {MAX_TEXTO_REPETIDO} caracteres"
        )
    return s * n


@StringMethods.register("vazio")
def _str_vazio(s: str) -> bool:
    return len(s) == 0


@StringMethods.register("maiusculo_primeiro")
def _str_capitalize(s: str) -> str:
    if not s:
        return s
    return s[0].upper() + s[1:]


@StringMethods.register("minusculo_primeiro")
def _str_lower_first(s: str) -> str:
    if not s:
        return s
    return s[0].lower() + s[1:]


@StringMethods.register("inverter")
def _str_reverse(s: str) -> str:
    return s[::-1]


@StringMethods.register("comeca_com", "String")
def _str_startswith(s: str, prefixo: str) -> bool:
    return s.startswith(prefixo)


@StringMethods.register("termina_com", "String")
def _str_endswith(s: str, sufixo: str) -> bool:
    return s.endswith(sufixo)


@StringMethods.register("ultimo_indice", "String")
def _str_rfind(s: str, sub: str) -> int:
    return s.rfind(sub)


# ============================================================
# 5. ARRAY METHOD DISPATCHER
# ============================================================


class ArrayMethods:
    """Dispatch de metodos de array em GuruDev."""

    # Recebem funcao; o interpretador a entrega pronta para ser chamada.
    COM_FUNCAO = frozenset({"mapear", "filtrar"})

    # Alteram a propria lista; recusados quando ela parte de constante.
    MUTADORES = frozenset(
        {
            "adicionar",
            "push",
            "pop",
            "remover_ultimo",
            "remover",
            "inserir",
            "ordenar",
            "inverter",
            "limpar",
        }
    )

    _METHODS = {}

    @classmethod
    def dispatch(cls, obj_list: list, metodo: str, args: list) -> Any:
        handler = cls._METHODS.get(metodo)
        if handler:
            return handler(obj_list, *args)
        raise GuruDevError(f"metodo '{metodo}' nao existe em Array")

    @classmethod
    def register(cls, name, *tipos, opcionais=0):
        def decorator(fn):
            cls._METHODS[name] = _assinatura(
                name, *tipos, opcionais=opcionais, receptor=True
            )(fn)
            return fn

        return decorator


# Register all array methods


@ArrayMethods.register("tamanho")
def _arr_tamanho(arr: list) -> int:
    return len(arr)


@ArrayMethods.register("length")
def _arr_length(arr: list) -> int:
    return len(arr)


@ArrayMethods.register("adicionar", "qualquer")
def _arr_adicionar(arr: list, item) -> None:
    arr.append(item)
    return None


@ArrayMethods.register("push", "qualquer")
def _arr_push(arr: list, item) -> None:
    arr.append(item)
    return None


@ArrayMethods.register("remover_ultimo")
def _arr_remover_ultimo(arr: list):
    if not arr:
        raise GuruDevError("remover_ultimo() em array vazio")
    return arr.pop()


@ArrayMethods.register("pop")
def _arr_pop(arr: list):
    if not arr:
        raise GuruDevError("pop() em array vazio")
    return arr.pop()


@ArrayMethods.register("contem", "qualquer")
def _arr_contem(arr: list, item) -> bool:
    return _posicao(arr, item) >= 0


@ArrayMethods.register("ordenar")
def _arr_ordenar(arr: list) -> list:
    _exigir_comparaveis("ordenar", arr)
    arr.sort()
    return arr


@ArrayMethods.register("juntar", "qualquer", opcionais=1)
def _arr_juntar(arr: list, sep: str = ", ") -> str:
    return Builtins._repr(sep).join(Builtins._repr(x) for x in arr)


@ArrayMethods.register("remover", "qualquer")
def _arr_remover(arr: list, item) -> None:
    posicao = _posicao(arr, item)
    if posicao >= 0:
        del arr[posicao]
    return None


@ArrayMethods.register("inserir", "Int", "qualquer")
def _arr_inserir(arr: list, indice: int, item) -> None:
    arr.insert(indice, item)
    return None


@ArrayMethods.register("inverter")
def _arr_inverter(arr: list) -> list:
    arr.reverse()
    return arr


@ArrayMethods.register("vazio")
def _arr_vazio(arr: list) -> bool:
    return len(arr) == 0


@ArrayMethods.register("fatia", "Int", "Int ou nulo", opcionais=1)
def _arr_fatia(arr: list, inicio: int, fim: int = -1) -> list:
    if fim == -1 or fim is None:
        return arr[inicio:]
    return arr[inicio:fim]


@ArrayMethods.register("primeiro")
def _arr_primeiro(arr: list):
    if not arr:
        raise GuruDevError("primeiro() em array vazio")
    return arr[0]


@ArrayMethods.register("ultimo")
def _arr_ultimo(arr: list):
    if not arr:
        raise GuruDevError("ultimo() em array vazio")
    return arr[-1]


@ArrayMethods.register("indice", "qualquer")
def _arr_indice(arr: list, item) -> int:
    posicao = _posicao(arr, item)
    if posicao < 0:
        raise GuruDevError("indice(): valor nao encontrado no Array")
    return posicao


@ArrayMethods.register("limpar")
def _arr_limpar(arr: list) -> None:
    arr.clear()
    return None


@ArrayMethods.register("copiar")
def _arr_copiar(arr: list) -> list:
    return list(arr)


@ArrayMethods.register("mapear", "funcao")
def _arr_map(arr: list, func) -> list:
    # copia: a funcao pode alterar a lista que esta sendo percorrida
    return [func(x) for x in list(arr)]


@ArrayMethods.register("filtrar", "funcao")
def _arr_filtrar(arr: list, func) -> list:
    return [x for x in list(arr) if func(x)]


# ============================================================
# 6. OBJECT METHOD DISPATCHER
# ============================================================


class ObjectMethods:
    """Dispatch de metodos de Object em GuruDev.

    Funcao guardada no objeto tem precedencia sobre o metodo de mesmo nome;
    quem decide isso e o interpretador.
    """

    # Alteram o proprio objeto; recusados quando ele parte de constante.
    MUTADORES = frozenset({"remover", "limpar"})

    _METHODS = {}

    @classmethod
    def dispatch(cls, objeto: dict, metodo: str, args: list) -> Any:
        handler = cls._METHODS.get(metodo)
        if handler:
            return handler(objeto, *args)
        raise GuruDevError(f"metodo '{metodo}' nao existe em Object")

    @classmethod
    def register(cls, name, *tipos, opcionais=0):
        def decorator(fn):
            cls._METHODS[name] = _assinatura(
                name, *tipos, opcionais=opcionais, receptor=True
            )(fn)
            return fn

        return decorator


@ObjectMethods.register("chaves")
def _obj_chaves(objeto: dict) -> list:
    return list(objeto)


@ObjectMethods.register("valores")
def _obj_valores(objeto: dict) -> list:
    return list(objeto.values())


@ObjectMethods.register("itens")
def _obj_itens(objeto: dict) -> list:
    """Lista de pares [chave, valor]."""
    return [[chave, valor] for chave, valor in objeto.items()]


@ObjectMethods.register("tem_chave", "String")
def _obj_tem_chave(objeto: dict, chave: str) -> bool:
    return chave in objeto


@ObjectMethods.register("obter", "String", "qualquer", opcionais=1)
def _obj_obter(objeto: dict, chave: str, padrao=None):
    """Valor da chave; se ela faltar, o padrao (nulo quando omitido)."""
    return objeto.get(chave, padrao)


@ObjectMethods.register("remover", "String")
def _obj_remover(objeto: dict, chave: str) -> None:
    """Remove a chave; se ela faltar, nada muda, como em Array."""
    objeto.pop(chave, None)
    return None


@ObjectMethods.register("tamanho")
def _obj_tamanho(objeto: dict) -> int:
    return len(objeto)


@ObjectMethods.register("vazio")
def _obj_vazio(objeto: dict) -> bool:
    return not objeto


@ObjectMethods.register("limpar")
def _obj_limpar(objeto: dict) -> None:
    objeto.clear()
    return None


@ObjectMethods.register("copiar")
def _obj_copiar(objeto: dict) -> dict:
    return dict(objeto)
