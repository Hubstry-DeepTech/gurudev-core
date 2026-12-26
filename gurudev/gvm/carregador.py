"""
Carregador seguro de arquivos GuruByte (.gurub).

Trata todo arquivo .gurub como entrada nao confiavel:
- Nunca utiliza pickle, eval, exec, marshal ou importacao dinamica.
- Separa linhas exclusivamente por '\\n' (preservando separadores Unicode como
  U+2028, U+2029 e U+0085 em textos, nomes e autoria).
- Aceita apenas digitos ASCII ([0-9]) em todos os campos numericos do formato.
- Valida tamanho maximo antes da leitura completa, codificacao UTF-8 estrita,
  ausencia de bytes nulos, estrutura de secoes, cabecalho, versao, SHA-256,
  limites estruturais, coordenadas GuruMatrix 5D, constantes, opcodes,
  operandos, saltos e invariantes de fluxo (altura da pilha, profundidade de
  escopos e profundidade de iteradores em todos os caminhos alcancaveis).

NOTA DE SEGURANCA SOBRE SHA-256:
O checksum SHA-256 no rodape detecta corrupcao acidental ou truncamento do
arquivo .gurub, mas NAO protege contra falsificacao deliberada: quem tem
poder para alterar o arquivo tambem pode recalcular o SHA-256. Autenticidade
exigiria assinatura criptografica com chave verificavel externamente.
"""

from __future__ import annotations

import hmac
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union

from ..compilador.gurub import (
    GURUB_ENCODING,
    GURUB_MAGIC,
    GURUB_VERSAO,
    calcular_sha256_corpo,
)
from ..compilador.ir import (
    CASOS_GRAMATICAIS,
    OPCODES_VALIDOS,
    OPERADORES_BINARIOS,
    OPERADORES_COMPARACAO,
    OPERADORES_UNARIOS,
    TIPOS_BLOCO,
    BlocoCodigo,
    Instrucao,
    ModuloGurub,
    ParametroIR,
)
from ..erros import GuruDevError
from ..gurumatrix import Coordenada5D, ErroGuruMatrix


class ErroCarregamentoGurub(GuruDevError):
    """Erro de formato, integridade ou seguranca ao carregar um arquivo .gurub."""


@dataclass(frozen=True)
class LimitesCarregador:
    """Limites defensivos para carregamento de arquivos .gurub nao confiaveis."""

    max_tamanho_bytes: int = 10 * 1024 * 1024  # 10 MiB
    max_coordenadas: int = 65_536
    max_constantes: int = 65_536
    max_tamanho_string: int = 1_000_000
    max_digitos_int: int = 4_300
    max_blocos: int = 16_384
    max_instrucoes_bloco: int = 100_000
    max_instrucoes_total: int = 500_000
    max_parametros: int = 256
    max_elementos_colecao: int = 100_000
    max_pilha: int = 10_000
    max_escopos: int = 1_024
    max_iteradores: int = 256


LIMITES_PADRAO = LimitesCarregador()

# Todas as expressoes numericas aceitam exclusivamente digitos ASCII [0-9].
_RE_COORD = re.compile(r"^C([0-9]{4,}): (.+)$")
_RE_CONST = re.compile(r"^K([0-9]{4,}): (.+)$")
_RE_BLOCK = re.compile(r"^BLOCK ([0-9]{4,}): (\{.*\})$")
_RE_INSTR = re.compile(
    r"^  ([0-9]{4,}): ([A-Z][A-Z0-9_]*)(?: (.+))? @L([0-9]+) @C([0-9]{4,})$"
)
_RE_CHECKSUM = re.compile(r"^SHA256-([0-9a-fA-F]{64})$")
_RE_CONST_REF = re.compile(r"^K([0-9]{4,})$")
_RE_JUMP_REF = re.compile(r"^([0-9]{4,})$")
_RE_INT_ASCII = re.compile(r"^-?([0-9]+)$")
_RE_FLOAT_ASCII = re.compile(
    r"^-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$"
)

_OPCODES_SEM_OPERANDO = frozenset(
    {
        "POP",
        "TO_BOOL",
        "ENTER_SCOPE",
        "EXIT_SCOPE",
        "ITER_INIT",
        "ITER_POP",
        "LOAD_INDEX",
        "CHECK_INDEX_WRITE",
        "STORE_INDEX",
        "RETURN",
        "HALT",
    }
)
_OPCODES_SALTO = frozenset({"JUMP", "JUMP_IF_FALSE", "JUMP_IF_TRUE", "ITER_NEXT"})
_OPCODES_STR = frozenset(
    {"LOAD_VAR", "LOAD_IDENT", "CHECK_IMMUTABLE", "LOAD_PROP", "FLOW_ERROR"}
)
_OPCODES_CONTAGEM = frozenset({"BUILD_ARRAY", "BUILD_OBJECT"})


def _eh_digitos_ascii(texto: str) -> bool:
    """Retorna True apenas se texto for nao vazio e contiver so digitos 0-9 ASCII."""
    return bool(texto) and texto.isascii() and texto.isdigit()


def _linha_em_branco(linha: str) -> bool:
    """Considera em branco apenas linhas vazias ou com espacos/tabs ASCII."""
    return linha.strip(" \t") == ""


def _json_estrito(texto: str, contexto: str) -> Any:
    """Decodifica JSON recusando NaN/Infinity e erros crus."""

    def _recusar_constante(token: str) -> Any:
        raise ErroCarregamentoGurub(
            f"constante JSON nao finita '{token}' em {contexto}"
        )

    try:
        return json.loads(texto, parse_constant=_recusar_constante)
    except ErroCarregamentoGurub:
        raise
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        raise ErroCarregamentoGurub(f"JSON invalido em {contexto}: {exc}") from None


def _eh_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _exigir_dict_chaves(obj: Any, chaves: Set[str], contexto: str) -> Dict[str, Any]:
    if not isinstance(obj, dict):
        raise ErroCarregamentoGurub(f"{contexto}: esperado objeto JSON")
    encontradas = set(obj.keys())
    if encontradas != chaves:
        faltando = sorted(chaves - encontradas)
        extras = sorted(encontradas - chaves)
        raise ErroCarregamentoGurub(
            f"{contexto}: chaves invalidas (faltando={faltando}, extras={extras})"
        )
    return obj


def _exigir_str_nao_vazia(val: Any, contexto: str, max_len: int) -> str:
    if not isinstance(val, str) or not val:
        raise ErroCarregamentoGurub(f"{contexto}: esperado texto nao vazio")
    if len(val) > max_len:
        raise ErroCarregamentoGurub(f"{contexto}: texto excede limite de tamanho")
    return val


def _exigir_str_ou_vazia(val: Any, contexto: str, max_len: int) -> str:
    if not isinstance(val, str):
        raise ErroCarregamentoGurub(f"{contexto}: esperado texto")
    if len(val) > max_len:
        raise ErroCarregamentoGurub(f"{contexto}: texto excede limite de tamanho")
    return val


def _exigir_caso_opcional(val: Any, contexto: str) -> Optional[str]:
    if val is None:
        return None
    if not isinstance(val, str) or val not in CASOS_GRAMATICAIS:
        raise ErroCarregamentoGurub(f"{contexto}: caso gramatical invalido '{val}'")
    return val


def _parse_pares_chave_valor(linhas: List[str], secao: str) -> Dict[str, str]:
    pares: Dict[str, str] = {}
    for linha in linhas:
        if _linha_em_branco(linha):
            continue
        if ":" not in linha:
            raise ErroCarregamentoGurub(
                f"linha malformada na secao [{secao}]: '{linha[:60]}'"
            )
        chave, valor = linha.split(":", 1)
        chave = chave.strip(" \t")
        valor = valor.strip(" \t")
        if not chave:
            raise ErroCarregamentoGurub(f"chave vazia na secao [{secao}]")
        if chave in pares:
            raise ErroCarregamentoGurub(f"campo duplicado '{chave}' na secao [{secao}]")
        pares[chave] = valor
    return pares


def _dividir_secoes_corpo(corpo: str) -> Dict[str, List[str]]:
    ordem_esperada = ["HEADER", "CONTEXT", "CONSTANTS", "CODEBLOCKS"]
    secoes: Dict[str, List[str]] = {}
    atual: Optional[str] = None
    ordem_vista: List[str] = []

    for linha in corpo.split("\n"):
        if linha.startswith("[") and linha.endswith("]") and len(linha) > 2:
            nome = linha[1:-1]
            if nome not in ordem_esperada:
                raise ErroCarregamentoGurub(f"secao desconhecida '[{nome}]'")
            if nome in secoes:
                raise ErroCarregamentoGurub(f"secao duplicada '[{nome}]'")
            secoes[nome] = []
            ordem_vista.append(nome)
            atual = nome
        else:
            if atual is None:
                if not _linha_em_branco(linha):
                    raise ErroCarregamentoGurub("conteudo inesperado antes de [HEADER]")
            else:
                secoes[atual].append(linha)

    if ordem_vista != ordem_esperada:
        raise ErroCarregamentoGurub(
            f"secoes ausentes ou fora de ordem: esperado {ordem_esperada}, "
            f"recebido {ordem_vista}"
        )
    return secoes


def _validar_header(linhas: List[str]) -> Tuple[str, Optional[str]]:
    pares = _parse_pares_chave_valor(linhas, "HEADER")
    permitidos = {"Signature", "Version", "Encoding", "Compiler", "Source"}
    extras = set(pares.keys()) - permitidos
    if extras:
        raise ErroCarregamentoGurub(
            f"campos desconhecidos em [HEADER]: {', '.join(sorted(extras))}"
        )
    if pares.get("Signature") != GURUB_MAGIC:
        raise ErroCarregamentoGurub(
            f"assinatura de formato invalida em [HEADER]: esperado '{GURUB_MAGIC}'"
        )
    versao = pares.get("Version", "")
    if versao != GURUB_VERSAO:
        raise ErroCarregamentoGurub(
            f"versao .gurub nao suportada: '{versao}' (suportada: '{GURUB_VERSAO}')"
        )
    if pares.get("Encoding") != GURUB_ENCODING:
        raise ErroCarregamentoGurub(
            f"codificacao nao suportada em [HEADER]: '{pares.get('Encoding')}'"
        )
    if not pares.get("Compiler"):
        raise ErroCarregamentoGurub("campo 'Compiler' ausente em [HEADER]")
    return versao, pares.get("Source")


def _validar_footer(rodape: str, corpo_bruto: str) -> Tuple[str, str]:
    linhas = rodape.split("\n")
    pares = _parse_pares_chave_valor(linhas, "FOOTER")
    permitidos = {"Checksum", "Authorship", "Compiled With", "MatrixVersion"}
    if "Signature" in pares:
        raise ErroCarregamentoGurub(
            "campo 'Signature' nao e permitido em [FOOTER]; use 'Authorship'"
        )
    extras = set(pares.keys()) - permitidos
    if extras:
        raise ErroCarregamentoGurub(
            f"campos desconhecidos em [FOOTER]: {', '.join(sorted(extras))}"
        )

    checksum_bruto = pares.get("Checksum", "")
    m = _RE_CHECKSUM.match(checksum_bruto)
    if not m:
        raise ErroCarregamentoGurub(
            "checksum SHA-256 ausente ou malformado em [FOOTER]"
        )
    digest_declarado = m.group(1).lower()
    digest_calculado = calcular_sha256_corpo(corpo_bruto)
    if not hmac.compare_digest(digest_declarado, digest_calculado):
        raise ErroCarregamentoGurub(
            "falha de integridade: checksum SHA-256 nao confere com o conteudo"
        )

    autoria = pares.get("Authorship", "").strip(" \t")
    if not autoria:
        raise ErroCarregamentoGurub("campo 'Authorship' ausente em [FOOTER]")
    if pares.get("MatrixVersion") != "GuruMatrix[5D]":
        raise ErroCarregamentoGurub(
            f"MatrixVersion invalida em [FOOTER]: '{pares.get('MatrixVersion')}'"
        )
    return digest_declarado, autoria


def _validar_contexto(
    linhas: List[str], limites: LimitesCarregador
) -> List[Coordenada5D]:
    formato: Optional[str] = None
    qtd_declarada: Optional[int] = None
    coordenadas: List[Coordenada5D] = []

    for linha in linhas:
        if _linha_em_branco(linha):
            continue
        if linha.startswith("Format:"):
            if formato is not None:
                raise ErroCarregamentoGurub("campo 'Format' duplicado em [CONTEXT]")
            formato = linha.split(":", 1)[1].strip(" \t")
            continue
        if linha.startswith("Coordinates:"):
            if qtd_declarada is not None:
                raise ErroCarregamentoGurub(
                    "campo 'Coordinates' duplicado em [CONTEXT]"
                )
            bruto = linha.split(":", 1)[1].strip(" \t")
            if not _eh_digitos_ascii(bruto):
                raise ErroCarregamentoGurub("campo 'Coordinates' invalido em [CONTEXT]")
            if len(bruto) > 10:
                raise ErroCarregamentoGurub(
                    "campo 'Coordinates' excede limite em [CONTEXT]"
                )
            qtd_declarada = int(bruto)
            if qtd_declarada > limites.max_coordenadas:
                raise ErroCarregamentoGurub(
                    f"numero de coordenadas ({qtd_declarada}) excede o limite "
                    f"({limites.max_coordenadas})"
                )
            continue

        m = _RE_COORD.match(linha)
        if not m:
            raise ErroCarregamentoGurub(
                f"entrada invalida em [CONTEXT]: '{linha[:60]}'"
            )
        idx_txt = m.group(1)
        if len(idx_txt) > 10:
            raise ErroCarregamentoGurub("indice de coordenada grande demais")
        idx = int(idx_txt)
        if idx != len(coordenadas):
            raise ErroCarregamentoGurub(
                f"indice de coordenada fora de sequencia: "
                f"esperado C{len(coordenadas):04d}, recebido C{idx:04d}"
            )
        if len(coordenadas) >= limites.max_coordenadas:
            raise ErroCarregamentoGurub(
                f"numero de coordenadas excede o limite ({limites.max_coordenadas})"
            )
        obj = _json_estrito(m.group(2), f"[CONTEXT] C{idx:04d}")
        try:
            coord = Coordenada5D.de_dict(obj)
        except ErroGuruMatrix as exc:
            raise ErroCarregamentoGurub(
                f"coordenada invalida em [CONTEXT] C{idx:04d}: {exc}"
            ) from None
        coordenadas.append(coord)

    if formato != "GuruMatrix5D-Sparse":
        raise ErroCarregamentoGurub(
            f"formato de contexto invalido em [CONTEXT]: '{formato}'"
        )
    if qtd_declarada is None or qtd_declarada != len(coordenadas):
        raise ErroCarregamentoGurub(
            f"contagem de coordenadas divergente em [CONTEXT]: "
            f"declarado {qtd_declarada}, encontrado {len(coordenadas)}"
        )
    if not coordenadas:
        raise ErroCarregamentoGurub("[CONTEXT] deve conter ao menos a coordenada C0000")
    return coordenadas


def _validar_constantes(linhas: List[str], limites: LimitesCarregador) -> List[Any]:
    constantes: List[Any] = []
    for linha in linhas:
        if _linha_em_branco(linha):
            continue
        m = _RE_CONST.match(linha)
        if not m:
            raise ErroCarregamentoGurub(
                f"entrada invalida em [CONSTANTS]: '{linha[:60]}'"
            )
        idx_txt = m.group(1)
        if len(idx_txt) > 10:
            raise ErroCarregamentoGurub("indice de constante grande demais")
        idx = int(idx_txt)
        if idx != len(constantes):
            raise ErroCarregamentoGurub(
                f"indice de constante fora de sequencia: "
                f"esperado K{len(constantes):04d}, recebido K{idx:04d}"
            )
        if len(constantes) >= limites.max_constantes:
            raise ErroCarregamentoGurub(
                f"numero de constantes excede o limite ({limites.max_constantes})"
            )
        spec = m.group(2)
        if spec == "null":
            constantes.append(None)
        elif spec == "bool true":
            constantes.append(True)
        elif spec == "bool false":
            constantes.append(False)
        elif spec.startswith("int "):
            num_txt = spec[4:].strip(" \t")
            m_int = _RE_INT_ASCII.match(num_txt)
            if not m_int:
                raise ErroCarregamentoGurub(f"constante int invalida em K{idx:04d}")
            digitos = m_int.group(1)
            if len(digitos) > limites.max_digitos_int:
                raise ErroCarregamentoGurub(
                    f"constante int em K{idx:04d} excede limite de digitos"
                )
            constantes.append(int(num_txt))
        elif spec.startswith("float "):
            flt_txt = spec[6:].strip(" \t")
            if flt_txt.lower() in (
                "nan",
                "+nan",
                "-nan",
                "inf",
                "+inf",
                "-inf",
                "infinity",
                "+infinity",
                "-infinity",
            ):
                raise ErroCarregamentoGurub(f"constante float nao finita em K{idx:04d}")
            if not _RE_FLOAT_ASCII.match(flt_txt):
                raise ErroCarregamentoGurub(f"constante float invalida em K{idx:04d}")
            try:
                val_f = float(flt_txt)
            except ValueError:
                raise ErroCarregamentoGurub(
                    f"constante float invalida em K{idx:04d}"
                ) from None
            if not math.isfinite(val_f):
                raise ErroCarregamentoGurub(f"constante float nao finita em K{idx:04d}")
            constantes.append(val_f)
        elif spec.startswith("str "):
            val_s = _json_estrito(spec[4:], f"[CONSTANTS] K{idx:04d}")
            if not isinstance(val_s, str):
                raise ErroCarregamentoGurub(f"constante str invalida em K{idx:04d}")
            if len(val_s) > limites.max_tamanho_string:
                raise ErroCarregamentoGurub(
                    f"constante str em K{idx:04d} excede limite de tamanho"
                )
            constantes.append(val_s)
        else:
            raise ErroCarregamentoGurub(
                f"tipo de constante nao suportado em K{idx:04d}"
            )
    return constantes


def _parse_operando_instrucao(
    opcode: str,
    operando_bruto: Optional[str],
    num_constantes: int,
    limites: LimitesCarregador,
    contexto: str,
) -> Any:
    if opcode in _OPCODES_SEM_OPERANDO:
        if operando_bruto is not None:
            raise ErroCarregamentoGurub(
                f"{contexto}: opcode '{opcode}' nao aceita operando"
            )
        return None

    if operando_bruto is None:
        raise ErroCarregamentoGurub(f"{contexto}: opcode '{opcode}' exige operando")

    if opcode == "LOAD":
        m = _RE_CONST_REF.match(operando_bruto)
        if not m or len(m.group(1)) > 10:
            raise ErroCarregamentoGurub(
                f"{contexto}: referencia de constante invalida '{operando_bruto}'"
            )
        k_idx = int(m.group(1))
        if not 0 <= k_idx < num_constantes:
            raise ErroCarregamentoGurub(
                f"{contexto}: constante K{k_idx:04d} fora dos limites "
                f"(total={num_constantes})"
            )
        return k_idx

    if opcode in _OPCODES_SALTO:
        m = _RE_JUMP_REF.match(operando_bruto)
        if not m or len(m.group(1)) > 10:
            raise ErroCarregamentoGurub(
                f"{contexto}: destino de salto invalido '{operando_bruto}'"
            )
        return int(m.group(1))

    val = _json_estrito(operando_bruto, contexto)

    if opcode == "BINARY_OP":
        if not isinstance(val, str) or val not in OPERADORES_BINARIOS:
            raise ErroCarregamentoGurub(
                f"{contexto}: operador binario invalido '{val}'"
            )
        return val

    if opcode == "COMPARE":
        if not isinstance(val, str) or val not in OPERADORES_COMPARACAO:
            raise ErroCarregamentoGurub(
                f"{contexto}: operador de comparacao invalido '{val}'"
            )
        return val

    if opcode == "UNARY_OP":
        if not isinstance(val, str) or val not in OPERADORES_UNARIOS:
            raise ErroCarregamentoGurub(f"{contexto}: operador unario invalido '{val}'")
        return val

    if opcode in _OPCODES_STR:
        return _exigir_str_nao_vazia(val, contexto, limites.max_tamanho_string)

    if opcode in _OPCODES_CONTAGEM:
        if not _eh_int(val) or not 0 <= val <= limites.max_elementos_colecao:
            raise ErroCarregamentoGurub(
                f"{contexto}: quantidade invalida para '{opcode}': {val}"
            )
        return val

    if opcode == "DECL_VAR":
        d = _exigir_dict_chaves(
            val,
            {"nome", "tipo", "constante", "caso", "tem_valor", "literal_nulo"},
            contexto,
        )
        _exigir_str_nao_vazia(d["nome"], f"{contexto}.nome", limites.max_tamanho_string)
        _exigir_str_ou_vazia(d["tipo"], f"{contexto}.tipo", limites.max_tamanho_string)
        _exigir_caso_opcional(d["caso"], f"{contexto}.caso")
        for bcampo in ("constante", "tem_valor", "literal_nulo"):
            if not isinstance(d[bcampo], bool):
                raise ErroCarregamentoGurub(f"{contexto}.{bcampo}: esperado booleano")
        return d

    if opcode == "STORE_VAR":
        d = _exigir_dict_chaves(val, {"nome", "caso", "literal_nulo"}, contexto)
        _exigir_str_nao_vazia(d["nome"], f"{contexto}.nome", limites.max_tamanho_string)
        _exigir_caso_opcional(d["caso"], f"{contexto}.caso")
        if not isinstance(d["literal_nulo"], bool):
            raise ErroCarregamentoGurub(f"{contexto}.literal_nulo: esperado booleano")
        return d

    if opcode == "DECL_FUNC":
        d = _exigir_dict_chaves(val, {"bloco", "caso"}, contexto)
        if not _eh_int(d["bloco"]) or d["bloco"] <= 0:
            raise ErroCarregamentoGurub(f"{contexto}.bloco: indice de bloco invalido")
        _exigir_caso_opcional(d["caso"], f"{contexto}.caso")
        return d

    if opcode == "LOAD_PROP_VAR":
        d = _exigir_dict_chaves(val, {"objeto", "propriedade"}, contexto)
        _exigir_str_nao_vazia(
            d["objeto"], f"{contexto}.objeto", limites.max_tamanho_string
        )
        _exigir_str_nao_vazia(
            d["propriedade"], f"{contexto}.propriedade", limites.max_tamanho_string
        )
        return d

    if opcode == "STORE_PROP":
        d = _exigir_dict_chaves(val, {"propriedade", "origem"}, contexto)
        _exigir_str_nao_vazia(
            d["propriedade"], f"{contexto}.propriedade", limites.max_tamanho_string
        )
        if d["origem"] is not None:
            _exigir_str_nao_vazia(
                d["origem"], f"{contexto}.origem", limites.max_tamanho_string
            )
        return d

    if opcode == "RESOLVE_CALLABLE":
        d = _exigir_dict_chaves(val, {"nome", "caso"}, contexto)
        _exigir_str_nao_vazia(d["nome"], f"{contexto}.nome", limites.max_tamanho_string)
        _exigir_caso_opcional(d["caso"], f"{contexto}.caso")
        return d

    if opcode == "CALL":
        d = _exigir_dict_chaves(val, {"argc", "caso"}, contexto)
        if not _eh_int(d["argc"]) or not 0 <= d["argc"] <= limites.max_parametros:
            raise ErroCarregamentoGurub(
                f"{contexto}.argc: quantidade de argumentos invalida"
            )
        _exigir_caso_opcional(d["caso"], f"{contexto}.caso")
        return d

    if opcode == "CHECK_METHOD_NAME":
        d = _exigir_dict_chaves(val, {"metodo", "eh_id_super"}, contexto)
        _exigir_str_nao_vazia(
            d["metodo"], f"{contexto}.metodo", limites.max_tamanho_string
        )
        if not isinstance(d["eh_id_super"], bool):
            raise ErroCarregamentoGurub(f"{contexto}.eh_id_super: esperado booleano")
        return d

    if opcode == "LOAD_METHOD_RECEIVER":
        d = _exigir_dict_chaves(val, {"objeto", "metodo"}, contexto)
        _exigir_str_nao_vazia(
            d["objeto"], f"{contexto}.objeto", limites.max_tamanho_string
        )
        _exigir_str_nao_vazia(
            d["metodo"], f"{contexto}.metodo", limites.max_tamanho_string
        )
        return d

    if opcode == "CALL_METHOD":
        d = _exigir_dict_chaves(val, {"metodo", "argc", "raiz", "origem"}, contexto)
        _exigir_str_nao_vazia(
            d["metodo"], f"{contexto}.metodo", limites.max_tamanho_string
        )
        if not _eh_int(d["argc"]) or not 0 <= d["argc"] <= limites.max_parametros:
            raise ErroCarregamentoGurub(
                f"{contexto}.argc: quantidade de argumentos invalida"
            )
        for campo_opt in ("raiz", "origem"):
            if d[campo_opt] is not None:
                _exigir_str_nao_vazia(
                    d[campo_opt], f"{contexto}.{campo_opt}", limites.max_tamanho_string
                )
        return d

    raise ErroCarregamentoGurub(f"{contexto}: opcode nao tratado '{opcode}'")


def _verificar_fluxo_bloco(bloco: BlocoCodigo, limites: LimitesCarregador) -> None:
    """Valida pilha, escopos e iteradores em todos os caminhos alcancaveis.

    Usa analise de fluxo de dados por lista de trabalho a partir de PC 0 com estado
    inicial (pilha=0, escopos=0, iteradores=0), exigindo consistencia exata em pontos
    de convergencia e impedindo estouro/subfluxo ou queda fora do fim do bloco.
    """
    n_instr = len(bloco.instrucoes)
    prefixo = f"BLOCK {bloco.id_bloco:04d}"
    estados: Dict[int, Tuple[int, int, int]] = {0: (0, 0, 0)}
    fila: List[int] = [0]

    def _agendar(alvo: int, estado: Tuple[int, int, int], origem_pc: int) -> None:
        s, sc, it = estado
        if s > limites.max_pilha:
            raise ErroCarregamentoGurub(
                f"bytecode inválido em {prefixo}:{origem_pc:04d}: "
                f"altura da pilha ({s}) excede limite ({limites.max_pilha})"
            )
        if sc > limites.max_escopos:
            raise ErroCarregamentoGurub(
                f"bytecode inválido em {prefixo}:{origem_pc:04d}: "
                f"profundidade de escopos ({sc}) excede limite ({limites.max_escopos})"
            )
        if it > limites.max_iteradores:
            raise ErroCarregamentoGurub(
                f"bytecode inválido em {prefixo}:{origem_pc:04d}: "
                f"profundidade de iteradores ({it}) excede limite "
                f"({limites.max_iteradores})"
            )
        if alvo >= n_instr:
            raise ErroCarregamentoGurub(
                f"bytecode inválido em {prefixo}:{origem_pc:04d}: "
                f"caminho termina sem HALT, RETURN ou salto"
            )
        anterior = estados.get(alvo)
        if anterior is None:
            estados[alvo] = estado
            fila.append(alvo)
        elif anterior != estado:
            raise ErroCarregamentoGurub(
                f"bytecode inválido em {prefixo}:{alvo:04d}: "
                f"estado inconsistente na convergencia de caminhos "
                f"(esperado pilha/escopo/iter={anterior}, recebido {estado})"
            )

    while fila:
        pc = fila.pop()
        s, sc, it = estados[pc]
        instr = bloco.instrucoes[pc]
        op = instr.opcode
        arg = instr.operando
        ctx = f"bytecode inválido em {prefixo}:{pc:04d} ({op})"

        def _exigir_pilha(minimo: int) -> None:
            if s < minimo:
                raise ErroCarregamentoGurub(
                    f"{ctx}: pilha insuficiente (altura={s}, necessario={minimo})"
                )

        if op in (
            "LOAD",
            "LOAD_VAR",
            "LOAD_IDENT",
            "LOAD_PROP_VAR",
            "RESOLVE_CALLABLE",
            "LOAD_METHOD_RECEIVER",
        ):
            _agendar(pc + 1, (s + 1, sc, it), pc)
        elif op in ("POP", "STORE_VAR"):
            _exigir_pilha(1)
            _agendar(pc + 1, (s - 1, sc, it), pc)
        elif op in ("TO_BOOL", "UNARY_OP", "LOAD_PROP"):
            _exigir_pilha(1)
            _agendar(pc + 1, (s, sc, it), pc)
        elif op in ("DECL_FUNC", "CHECK_IMMUTABLE", "CHECK_METHOD_NAME"):
            _agendar(pc + 1, (s, sc, it), pc)
        elif op == "DECL_VAR":
            if arg["tem_valor"]:
                _exigir_pilha(1)
                _agendar(pc + 1, (s - 1, sc, it), pc)
            else:
                _agendar(pc + 1, (s, sc, it), pc)
        elif op in ("BINARY_OP", "COMPARE", "LOAD_INDEX"):
            _exigir_pilha(2)
            _agendar(pc + 1, (s - 1, sc, it), pc)
        elif op == "CHECK_INDEX_WRITE":
            _exigir_pilha(2)
            _agendar(pc + 1, (s, sc, it), pc)
        elif op == "STORE_INDEX":
            _exigir_pilha(3)
            _agendar(pc + 1, (s - 3, sc, it), pc)
        elif op == "STORE_PROP":
            _exigir_pilha(2)
            _agendar(pc + 1, (s - 2, sc, it), pc)
        elif op == "BUILD_ARRAY":
            _exigir_pilha(arg)
            _agendar(pc + 1, (s - arg + 1, sc, it), pc)
        elif op == "BUILD_OBJECT":
            _exigir_pilha(2 * arg)
            _agendar(pc + 1, (s - 2 * arg + 1, sc, it), pc)
        elif op in ("CALL", "CALL_METHOD"):
            argc = arg["argc"]
            _exigir_pilha(argc + 1)
            _agendar(pc + 1, (s - argc, sc, it), pc)
        elif op == "ENTER_SCOPE":
            _agendar(pc + 1, (s, sc + 1, it), pc)
        elif op == "EXIT_SCOPE":
            if sc < 1:
                raise ErroCarregamentoGurub(f"{ctx}: EXIT_SCOPE sem escopo aberto")
            _agendar(pc + 1, (s, sc - 1, it), pc)
        elif op == "ITER_INIT":
            _exigir_pilha(1)
            _agendar(pc + 1, (s - 1, sc, it + 1), pc)
        elif op == "ITER_NEXT":
            if it < 1:
                raise ErroCarregamentoGurub(f"{ctx}: ITER_NEXT sem iterador ativo")
            _agendar(pc + 1, (s + 1, sc, it), pc)
            _agendar(arg, (s, sc, it - 1), pc)
        elif op == "ITER_POP":
            if it < 1:
                raise ErroCarregamentoGurub(f"{ctx}: ITER_POP sem iterador ativo")
            _agendar(pc + 1, (s, sc, it - 1), pc)
        elif op == "JUMP":
            _agendar(arg, (s, sc, it), pc)
        elif op in ("JUMP_IF_FALSE", "JUMP_IF_TRUE"):
            _exigir_pilha(1)
            _agendar(pc + 1, (s - 1, sc, it), pc)
            _agendar(arg, (s - 1, sc, it), pc)
        elif op == "RETURN":
            _exigir_pilha(1)
            if s != 1:
                raise ErroCarregamentoGurub(
                    f"{ctx}: RETURN exige exatamente 1 valor na pilha (altura={s})"
                )
        elif op == "FLOW_ERROR":
            pass
        elif op == "HALT":
            if bloco.tipo != "modulo":
                raise ErroCarregamentoGurub(f"{ctx}: HALT permitido apenas em 'modulo'")
            if s != 0 or sc != 0 or it != 0:
                raise ErroCarregamentoGurub(
                    f"{ctx}: HALT com pilha ({s}), escopos ({sc}) "
                    f"ou iteradores ({it}) pendentes"
                )
        else:
            raise ErroCarregamentoGurub(f"{ctx}: opcode nao suportado na verificacao")


def _validar_codeblocks(
    linhas: List[str],
    num_coordenadas: int,
    num_constantes: int,
    limites: LimitesCarregador,
) -> List[BlocoCodigo]:
    blocos: List[BlocoCodigo] = []
    bloco_atual: Optional[BlocoCodigo] = None
    total_instrucoes = 0

    for linha in linhas:
        if _linha_em_branco(linha):
            continue

        m_blk = _RE_BLOCK.match(linha)
        if m_blk:
            bid_txt = m_blk.group(1)
            if len(bid_txt) > 10:
                raise ErroCarregamentoGurub("indice de bloco grande demais")
            bid = int(bid_txt)
            if bid != len(blocos):
                raise ErroCarregamentoGurub(
                    f"bloco fora de sequencia: esperado BLOCK {len(blocos):04d}, "
                    f"recebido BLOCK {bid:04d}"
                )
            if len(blocos) >= limites.max_blocos:
                raise ErroCarregamentoGurub(
                    f"numero de blocos excede o limite ({limites.max_blocos})"
                )
            meta = _json_estrito(m_blk.group(2), f"BLOCK {bid:04d}")
            if not isinstance(meta, dict):
                raise ErroCarregamentoGurub(f"BLOCK {bid:04d}: metadados invalidos")

            tipo = meta.get("tipo")
            if not isinstance(tipo, str) or tipo not in TIPOS_BLOCO:
                raise ErroCarregamentoGurub(
                    f"BLOCK {bid:04d}: tipo de bloco invalido '{tipo}'"
                )
            if bid == 0 and tipo != "modulo":
                raise ErroCarregamentoGurub("BLOCK 0000 deve ser do tipo 'modulo'")
            if bid > 0 and tipo == "modulo":
                raise ErroCarregamentoGurub(
                    f"BLOCK {bid:04d}: apenas BLOCK 0000 pode ser 'modulo'"
                )

            nome = _exigir_str_nao_vazia(
                meta.get("nome"), f"BLOCK {bid:04d}.nome", limites.max_tamanho_string
            )
            parametros: List[ParametroIR] = []
            tipo_retorno: Optional[str] = None
            caso_gram: Optional[str] = None

            if tipo == "funcao":
                _exigir_dict_chaves(
                    meta,
                    {"tipo", "nome", "parametros", "tipo_retorno", "caso"},
                    f"BLOCK {bid:04d}",
                )
                raw_params = meta["parametros"]
                if not isinstance(raw_params, list):
                    raise ErroCarregamentoGurub(
                        f"BLOCK {bid:04d}.parametros: esperado lista"
                    )
                if len(raw_params) > limites.max_parametros:
                    raise ErroCarregamentoGurub(
                        f"BLOCK {bid:04d}: numero de parametros excede o limite"
                    )
                for pidx, p in enumerate(raw_params):
                    pd = _exigir_dict_chaves(
                        p,
                        {"nome", "tipo", "padrao_bloco"},
                        f"BLOCK {bid:04d}.parametros[{pidx}]",
                    )
                    p_nome = _exigir_str_nao_vazia(
                        pd["nome"],
                        f"BLOCK {bid:04d}.parametros[{pidx}].nome",
                        limites.max_tamanho_string,
                    )
                    p_tipo = _exigir_str_ou_vazia(
                        pd["tipo"],
                        f"BLOCK {bid:04d}.parametros[{pidx}].tipo",
                        limites.max_tamanho_string,
                    )
                    p_pad = pd["padrao_bloco"]
                    if p_pad is not None and (not _eh_int(p_pad) or p_pad <= 0):
                        raise ErroCarregamentoGurub(
                            f"BLOCK {bid:04d}.parametros[{pidx}].padrao_bloco invalido"
                        )
                    parametros.append(
                        ParametroIR(nome=p_nome, tipo=p_tipo, padrao_bloco=p_pad)
                    )
                if meta["tipo_retorno"] is not None:
                    tipo_retorno = _exigir_str_nao_vazia(
                        meta["tipo_retorno"],
                        f"BLOCK {bid:04d}.tipo_retorno",
                        limites.max_tamanho_string,
                    )
                caso_gram = _exigir_caso_opcional(meta["caso"], f"BLOCK {bid:04d}.caso")
            else:
                _exigir_dict_chaves(meta, {"tipo", "nome"}, f"BLOCK {bid:04d}")

            bloco_atual = BlocoCodigo(
                id_bloco=bid,
                tipo=tipo,
                nome=nome,
                parametros=tuple(parametros),
                tipo_retorno=tipo_retorno,
                caso_gramatical=caso_gram,
            )
            blocos.append(bloco_atual)
            continue

        if bloco_atual is None:
            raise ErroCarregamentoGurub(
                f"instrucao fora de bloco em [CODEBLOCKS]: '{linha[:60]}'"
            )

        m_ins = _RE_INSTR.match(linha)
        if not m_ins:
            raise ErroCarregamentoGurub(
                f"instrucao malformada em BLOCK {bloco_atual.id_bloco:04d}: "
                f"'{linha[:60]}'"
            )
        pc_txt, opcode, op_bruto, linha_txt, coord_txt = m_ins.groups()
        if len(pc_txt) > 10 or len(linha_txt) > 10 or len(coord_txt) > 10:
            raise ErroCarregamentoGurub(
                f"numero de metadado grande demais em BLOCK {bloco_atual.id_bloco:04d}"
            )
        pc = int(pc_txt)
        linha_src = int(linha_txt)
        coord_id = int(coord_txt)

        if pc != len(bloco_atual.instrucoes):
            raise ErroCarregamentoGurub(
                f"PC fora de sequencia em BLOCK {bloco_atual.id_bloco:04d}: "
                f"esperado {len(bloco_atual.instrucoes):04d}, recebido {pc:04d}"
            )
        if len(bloco_atual.instrucoes) >= limites.max_instrucoes_bloco:
            raise ErroCarregamentoGurub(
                f"BLOCK {bloco_atual.id_bloco:04d} excede limite de instrucoes "
                f"({limites.max_instrucoes_bloco})"
            )
        total_instrucoes += 1
        if total_instrucoes > limites.max_instrucoes_total:
            raise ErroCarregamentoGurub(
                f"total de instrucoes excede o limite ({limites.max_instrucoes_total})"
            )
        if opcode not in OPCODES_VALIDOS:
            raise ErroCarregamentoGurub(
                f"opcode desconhecido ou nao permitido '{opcode}' "
                f"em BLOCK {bloco_atual.id_bloco:04d}:{pc:04d}"
            )
        if not 0 <= coord_id < num_coordenadas:
            raise ErroCarregamentoGurub(
                f"coordenada @C{coord_id:04d} fora dos limites "
                f"em BLOCK {bloco_atual.id_bloco:04d}:{pc:04d}"
            )

        ctx = f"BLOCK {bloco_atual.id_bloco:04d}:{pc:04d} ({opcode})"
        operando = _parse_operando_instrucao(
            opcode, op_bruto, num_constantes, limites, ctx
        )
        bloco_atual.instrucoes.append(
            Instrucao(
                opcode=opcode,
                operando=operando,
                linha=linha_src,
                coordenada_id=coord_id,
            )
        )

    if not blocos:
        raise ErroCarregamentoGurub("[CODEBLOCKS] nao contem nenhum bloco")

    # Segunda passagem: validar saltos, referencias entre blocos e fluxo de pilha
    total_blocos = len(blocos)
    for bloco in blocos:
        n_instr = len(bloco.instrucoes)
        if n_instr == 0:
            raise ErroCarregamentoGurub(
                f"BLOCK {bloco.id_bloco:04d} nao contem instrucoes"
            )
        for p in bloco.parametros:
            if p.padrao_bloco is not None:
                if not 1 <= p.padrao_bloco < total_blocos:
                    raise ErroCarregamentoGurub(
                        f"BLOCK {bloco.id_bloco:04d}: padrao_bloco "
                        f"{p.padrao_bloco} fora dos limites"
                    )
                if blocos[p.padrao_bloco].tipo != "padrao":
                    raise ErroCarregamentoGurub(
                        f"BLOCK {bloco.id_bloco:04d}: padrao_bloco "
                        f"{p.padrao_bloco} nao e do tipo 'padrao'"
                    )
        for pc, instr in enumerate(bloco.instrucoes):
            if instr.opcode in _OPCODES_SALTO:
                alvo = instr.operando
                if not 0 <= alvo < n_instr:
                    raise ErroCarregamentoGurub(
                        f"salto fora dos limites em BLOCK {bloco.id_bloco:04d}:"
                        f"{pc:04d}: destino {alvo}, tamanho do bloco {n_instr}"
                    )
            elif instr.opcode == "DECL_FUNC":
                alvo_blk = instr.operando["bloco"]
                if not 1 <= alvo_blk < total_blocos:
                    raise ErroCarregamentoGurub(
                        f"DECL_FUNC em BLOCK {bloco.id_bloco:04d}:{pc:04d} "
                        f"aponta para bloco inexistente {alvo_blk}"
                    )
                if blocos[alvo_blk].tipo != "funcao":
                    raise ErroCarregamentoGurub(
                        f"DECL_FUNC em BLOCK {bloco.id_bloco:04d}:{pc:04d} "
                        f"aponta para bloco {alvo_blk} que nao e 'funcao'"
                    )

        _verificar_fluxo_bloco(bloco, limites)

    return blocos


def carregar_gurub_texto(
    texto: str,
    limites: LimitesCarregador = LIMITES_PADRAO,
) -> ModuloGurub:
    """Valida e carrega um modulo .gurub a partir de texto UTF-8 ja decodificado."""
    if not isinstance(texto, str):
        raise ErroCarregamentoGurub("entrada .gurub deve ser texto")
    if "\x00" in texto:
        raise ErroCarregamentoGurub("arquivo .gurub contem byte nulo")
    if len(texto.encode("utf-8")) > limites.max_tamanho_bytes:
        raise ErroCarregamentoGurub(
            f"arquivo .gurub excede o limite de {limites.max_tamanho_bytes} bytes"
        )

    marcador = "[FOOTER]\n"
    ocorrencias = texto.count(marcador)
    if ocorrencias != 1:
        raise ErroCarregamentoGurub(
            "secao [FOOTER] ausente ou duplicada no arquivo .gurub"
        )
    corpo_bruto, rodape_bruto = texto.split(marcador, 1)

    digest, autoria = _validar_footer(rodape_bruto, corpo_bruto)
    secoes = _dividir_secoes_corpo(corpo_bruto)
    versao, fonte = _validar_header(secoes["HEADER"])
    coordenadas = _validar_contexto(secoes["CONTEXT"], limites)
    constantes = _validar_constantes(secoes["CONSTANTS"], limites)
    blocos = _validar_codeblocks(
        secoes["CODEBLOCKS"], len(coordenadas), len(constantes), limites
    )

    return ModuloGurub(
        versao=versao,
        coordenadas=coordenadas,
        constantes=constantes,
        blocos=blocos,
        fonte=fonte,
        autoria=autoria,
        checksum=digest,
    )


def carregar_gurub_bytes(
    dados: bytes,
    limites: LimitesCarregador = LIMITES_PADRAO,
) -> ModuloGurub:
    """Valida e carrega um modulo .gurub a partir de bytes nao confiaveis."""
    if not isinstance(dados, (bytes, bytearray)):
        raise ErroCarregamentoGurub("entrada .gurub deve ser bytes")
    if len(dados) > limites.max_tamanho_bytes:
        raise ErroCarregamentoGurub(
            f"arquivo .gurub excede o limite de {limites.max_tamanho_bytes} bytes"
        )
    if b"\x00" in dados:
        raise ErroCarregamentoGurub("arquivo .gurub contem byte nulo")
    try:
        texto = bytes(dados).decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise ErroCarregamentoGurub("arquivo .gurub nao e UTF-8 valido") from None
    return carregar_gurub_texto(texto, limites=limites)


def carregar_gurub(
    caminho: Union[str, Path],
    limites: LimitesCarregador = LIMITES_PADRAO,
) -> ModuloGurub:
    """Le e valida um arquivo .gurub em disco respeitando limites de tamanho."""
    arq = Path(caminho)
    try:
        with arq.open("rb") as f:
            dados = f.read(limites.max_tamanho_bytes + 1)
    except OSError as exc:
        raise ErroCarregamentoGurub(
            f"nao foi possivel ler '{arq}': {exc.strerror or exc}"
        ) from None
    return carregar_gurub_bytes(dados, limites=limites)
