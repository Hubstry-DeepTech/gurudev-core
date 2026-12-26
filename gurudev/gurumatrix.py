"""
GuruMatrix 5D — Matriz simbolico-semantica de classificacao, consulta e rastreio.

Define os 5 eixos da especificacao GURU_MATRIX5D.md (contagem a partir de 1):
  i (1..10): Categorias Ontologicas de Aristoteles
  j (1..10): Campos do Conhecimento / Relacoes Semanticas
  k (1..7):  Niveis Hermeneuticos canonicos (8..13 aceitos como anotacao fora da matriz)
  t (1..5):  Tempos de Execucao
  l (aberto): Paradigma ou linguagem-alvo

A matriz classifica, consulta e rastreia. Nunca altera o resultado da execucao
do programa e nao utiliza hash categorico nem vetor de significancia.
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .ast_nodes import Bloco, Node
from .erros import GuruDevError


class ErroGuruMatrix(GuruDevError):
    """Erro de validacao ou consulta na GuruMatrix 5D."""


# ============================================================
# 1. DEFINICAO DOS EIXOS (CONTAGEM A PARTIR DE 1)
# ============================================================

# Eixo 1 (i): 10 Categorias Ontologicas de Aristoteles
EIXO_ONTOLOGIA: Tuple[Tuple[int, str, str], ...] = (
    (1, "substancia", "Substância"),
    (2, "quantidade", "Quantidade"),
    (3, "qualidade", "Qualidade"),
    (4, "relacao", "Relação"),
    (5, "lugar", "Lugar"),
    (6, "tempo", "Tempo"),
    (7, "situacao", "Situação"),
    (8, "condicao", "Condição"),
    (9, "acao", "Ação"),
    (10, "paixao", "Paixão"),
)

# Eixo 2 (j): 10 Campos do Conhecimento / Relacoes Semanticas (GURU_MATRIX5D.md)
EIXO_CAMPO: Tuple[Tuple[int, str, str], ...] = (
    (1, "arte", "Arte"),
    (2, "ciencia", "Ciência"),
    (3, "filosofia", "Filosofia"),
    (4, "tradicao_espiritual", "Tradição Espiritual"),
    (5, "similitude", "Similitude"),
    (6, "homologia", "Homologia"),
    (7, "equivalencia", "Equivalência"),
    (8, "simetria", "Simetria"),
    (9, "equilibrio", "Equilíbrio"),
    (10, "compensacao", "Compensação"),
)

# Eixo 3 (k): 7 Niveis Hermeneuticos na matriz
EIXO_HERMENEUTICA: Tuple[Tuple[int, str, str], ...] = (
    (1, "literal", "Literal"),
    (2, "alegorico", "Alegórico"),
    (3, "moral", "Moral"),
    (4, "mistico", "Místico"),
    (5, "funcional", "Funcional"),
    (6, "estetico", "Estético"),
    (7, "ontologico", "Ontológico"),
)

# Niveis hermeneuticos estendidos (8..13): aceitos como anotacao, fora da matriz
NIVEIS_ESTENDIDOS: Tuple[Tuple[int, str, str], ...] = (
    (8, "holistico", "Holístico"),
    (9, "matematico", "Matemático"),
    (10, "simbolico", "Simbólico"),
    (11, "parabolico", "Parabólico"),
    (12, "historico", "Histórico"),
    (13, "linguistico", "Linguístico"),
)

# Eixo 4 (t): 5 Tempos de Execucao
EIXO_TEMPO: Tuple[Tuple[int, str, str], ...] = (
    (1, "compilacao", "Compilação"),
    (2, "interpretacao", "Interpretação"),
    (3, "execucao_linear", "Execução Linear"),
    (4, "execucao_paralela", "Execução Paralela"),
    (5, "visualizacao", "Visualização"),
)

# Aliases explicitamente admitidos pelas decisoes do autor e especificacao
_ALIASES_CAMPO: Dict[str, str] = {
    "espiritual": "tradicao_espiritual",
}

_ALIASES_TEMPO: Dict[str, str] = {
    "visualizacao/educacao": "visualizacao",
    "visualizacao_educacao": "visualizacao",
}

_CAMPO_AUSENTE = frozenset({"geral"})

_ONTOLOGIA_POR_ROTULO: Dict[str, int] = {canon: idx for idx, canon, _ in EIXO_ONTOLOGIA}
_ONTOLOGIA_POR_INDICE: Dict[int, Tuple[str, str]] = {
    idx: (canon, exib) for idx, canon, exib in EIXO_ONTOLOGIA
}

_CAMPO_POR_ROTULO: Dict[str, int] = {canon: idx for idx, canon, _ in EIXO_CAMPO}
_CAMPO_POR_INDICE: Dict[int, Tuple[str, str]] = {
    idx: (canon, exib) for idx, canon, exib in EIXO_CAMPO
}

_HERM_POR_ROTULO: Dict[str, int] = {canon: idx for idx, canon, _ in EIXO_HERMENEUTICA}
_HERM_POR_INDICE: Dict[int, Tuple[str, str]] = {
    idx: (canon, exib) for idx, canon, exib in EIXO_HERMENEUTICA
}

_ESTENDIDO_POR_ROTULO: Dict[str, int] = {
    canon: idx for idx, canon, _ in NIVEIS_ESTENDIDOS
}
_ESTENDIDO_POR_INDICE: Dict[int, Tuple[str, str]] = {
    idx: (canon, exib) for idx, canon, exib in NIVEIS_ESTENDIDOS
}

_TEMPO_POR_ROTULO: Dict[str, int] = {canon: idx for idx, canon, _ in EIXO_TEMPO}
_TEMPO_POR_INDICE: Dict[int, Tuple[str, str]] = {
    idx: (canon, exib) for idx, canon, exib in EIXO_TEMPO
}

_NAO_FILTRAR = object()

# Defaults preenchidos hoje pelo parser em Bloco (gurudev/parser.py)
_PARSER_DEFAULT_TEMPO = "compilacao"
_PARSER_DEFAULT_PARADIGMA = "imperativo"


# ============================================================
# 2. NORMALIZACAO E CONVERSAO ROTULO <-> INDICE
# ============================================================


def normalizar_rotulo(valor: str) -> str:
    """Remove acentos, converte para minusculas e normaliza espacos/hifens para '_'."""
    decomposed = unicodedata.normalize("NFD", valor)
    sem_acentos = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    limpo = sem_acentos.lower().strip()
    partes = limpo.replace("-", " ").replace("_", " ").split()
    return "_".join(partes)


def _sufixo_linha(lineno: Optional[int]) -> str:
    if lineno is None:
        return ""
    return f" (linha {lineno})"


def _validar_inteiro_nao_bool(valor: Any) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def validar_ontologia(valor: Any, lineno: Optional[int] = None) -> Optional[int]:
    """Converte rotulo ou indice (1..10) para indice 1-based de ontologia."""
    if valor is None:
        return None
    if _validar_inteiro_nao_bool(valor):
        if valor in _ONTOLOGIA_POR_INDICE:
            return valor
        raise ErroGuruMatrix(
            f"ontologia fora do eixo (1 a 10): {valor}{_sufixo_linha(lineno)}"
        )
    if isinstance(valor, str):
        norm = normalizar_rotulo(valor)
        if norm in _ONTOLOGIA_POR_ROTULO:
            return _ONTOLOGIA_POR_ROTULO[norm]
        raise ErroGuruMatrix(f"ontologia invalida '{valor}'{_sufixo_linha(lineno)}")
    raise ErroGuruMatrix(
        f"ontologia deve ser texto ou inteiro, recebeu {type(valor).__name__}"
        f"{_sufixo_linha(lineno)}"
    )


def validar_campo(valor: Any, lineno: Optional[int] = None) -> Optional[int]:
    """Converte rotulo ou indice (1..10) para indice 1-based de campo.

    'geral' equivale a ausencia de campo (None).
    'espiritual' equivale a 'tradicao_espiritual' (indice 4).
    """
    if valor is None:
        return None
    if _validar_inteiro_nao_bool(valor):
        if valor in _CAMPO_POR_INDICE:
            return valor
        raise ErroGuruMatrix(
            f"campo fora do eixo (1 a 10): {valor}{_sufixo_linha(lineno)}"
        )
    if isinstance(valor, str):
        norm = normalizar_rotulo(valor)
        if norm in _CAMPO_AUSENTE:
            return None
        norm = _ALIASES_CAMPO.get(norm, norm)
        if norm in _CAMPO_POR_ROTULO:
            return _CAMPO_POR_ROTULO[norm]
        raise ErroGuruMatrix(f"campo invalido '{valor}'{_sufixo_linha(lineno)}")
    raise ErroGuruMatrix(
        f"campo deve ser texto ou inteiro, recebeu {type(valor).__name__}"
        f"{_sufixo_linha(lineno)}"
    )


def validar_hermeneutica(
    valor: Any, lineno: Optional[int] = None
) -> Tuple[Optional[int], Optional[str]]:
    """Valida nivel hermeneutico e devolve (indice_matriz_1_a_7, nivel_estendido).

    Niveis 1..7 retornam (k, None).
    Niveis 8..13 retornam (None, nome_canonico) como anotacao fora da matriz.
    """
    if valor is None:
        return None, None
    if _validar_inteiro_nao_bool(valor):
        if valor in _HERM_POR_INDICE:
            return valor, None
        if valor in _ESTENDIDO_POR_INDICE:
            return None, _ESTENDIDO_POR_INDICE[valor][0]
        raise ErroGuruMatrix(
            f"nivel hermeneutico fora do eixo (1 a 7, estendidos 8 a 13): "
            f"{valor}{_sufixo_linha(lineno)}"
        )
    if isinstance(valor, str):
        norm = normalizar_rotulo(valor)
        if norm in _HERM_POR_ROTULO:
            return _HERM_POR_ROTULO[norm], None
        if norm in _ESTENDIDO_POR_ROTULO:
            return None, norm
        raise ErroGuruMatrix(
            f"nivel hermeneutico invalido '{valor}'{_sufixo_linha(lineno)}"
        )
    raise ErroGuruMatrix(
        f"nivel hermeneutico deve ser texto ou inteiro, recebeu "
        f"{type(valor).__name__}{_sufixo_linha(lineno)}"
    )


def validar_tempo(valor: Any, lineno: Optional[int] = None) -> Optional[int]:
    """Converte rotulo ou indice (1..5) para indice 1-based de tempo."""
    if valor is None:
        return None
    if _validar_inteiro_nao_bool(valor):
        if valor in _TEMPO_POR_INDICE:
            return valor
        raise ErroGuruMatrix(
            f"tempo fora do eixo (1 a 5): {valor}{_sufixo_linha(lineno)}"
        )
    if isinstance(valor, str):
        bruto = unicodedata.normalize("NFD", valor)
        sem_ac = "".join(ch for ch in bruto if unicodedata.category(ch) != "Mn")
        chave_barra = sem_ac.lower().strip()
        if chave_barra in _ALIASES_TEMPO:
            norm = _ALIASES_TEMPO[chave_barra]
        else:
            norm = normalizar_rotulo(valor)
            norm = _ALIASES_TEMPO.get(norm, norm)
        if norm in _TEMPO_POR_ROTULO:
            return _TEMPO_POR_ROTULO[norm]
        raise ErroGuruMatrix(f"tempo invalido '{valor}'{_sufixo_linha(lineno)}")
    raise ErroGuruMatrix(
        f"tempo deve ser texto ou inteiro, recebeu {type(valor).__name__}"
        f"{_sufixo_linha(lineno)}"
    )


def validar_paradigma(valor: Any, lineno: Optional[int] = None) -> Optional[str]:
    """Valida eixo aberto de paradigma (string nao vazia, normalizada)."""
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ErroGuruMatrix(
            f"paradigma deve ser texto, recebeu {type(valor).__name__}"
            f"{_sufixo_linha(lineno)}"
        )
    norm = normalizar_rotulo(valor)
    if not norm:
        raise ErroGuruMatrix(f"paradigma nao pode ser vazio{_sufixo_linha(lineno)}")
    return norm


def rotulo_para_indice(
    eixo: str, valor: Any, lineno: Optional[int] = None
) -> Optional[int]:
    """Converte um rotulo de eixo fechado para seu indice 1-based.

    Para 'campo' com valor 'geral', retorna None.
    Para 'hermeneutica' com niveis estendidos (8..13), retorna None (fora da matriz).
    """
    chave_eixo = normalizar_rotulo(eixo)
    if chave_eixo in ("i", "ont", "ontologia"):
        return validar_ontologia(valor, lineno=lineno)
    if chave_eixo in ("j", "clave", "campo"):
        return validar_campo(valor, lineno=lineno)
    if chave_eixo in ("k", "nivel", "hermeneutica"):
        idx, _ = validar_hermeneutica(valor, lineno=lineno)
        return idx
    if chave_eixo in ("t", "tempo"):
        return validar_tempo(valor, lineno=lineno)
    raise ErroGuruMatrix(
        f"eixo desconhecido ou sem indice fixo: '{eixo}'{_sufixo_linha(lineno)}"
    )


def indice_para_rotulo(eixo: str, indice: int, canonico: bool = False) -> str:
    """Converte um indice 1-based de eixo fechado para seu rotulo."""
    if not _validar_inteiro_nao_bool(indice):
        raise ErroGuruMatrix(
            f"indice do eixo '{eixo}' deve ser inteiro, recebeu {type(indice).__name__}"
        )
    chave_eixo = normalizar_rotulo(eixo)
    pos = 0 if canonico else 1
    if chave_eixo in ("i", "ont", "ontologia"):
        if indice in _ONTOLOGIA_POR_INDICE:
            return _ONTOLOGIA_POR_INDICE[indice][pos]
        raise ErroGuruMatrix(f"indice de ontologia fora do eixo (1 a 10): {indice}")
    if chave_eixo in ("j", "clave", "campo"):
        if indice in _CAMPO_POR_INDICE:
            return _CAMPO_POR_INDICE[indice][pos]
        raise ErroGuruMatrix(f"indice de campo fora do eixo (1 a 10): {indice}")
    if chave_eixo in ("k", "nivel", "hermeneutica"):
        if indice in _HERM_POR_INDICE:
            return _HERM_POR_INDICE[indice][pos]
        raise ErroGuruMatrix(f"indice de hermeneutica fora do eixo (1 a 7): {indice}")
    if chave_eixo in ("t", "tempo"):
        if indice in _TEMPO_POR_INDICE:
            return _TEMPO_POR_INDICE[indice][pos]
        raise ErroGuruMatrix(f"indice de tempo fora do eixo (1 a 5): {indice}")
    raise ErroGuruMatrix(f"eixo desconhecido: '{eixo}'")


# ============================================================
# 3. COORDENADA 5D E MATRIZ ESPARSA
# ============================================================

ChaveCelula = Tuple[
    Optional[int],
    Optional[int],
    Optional[int],
    Optional[int],
    Optional[str],
]


@dataclass(frozen=True)
class Coordenada5D:
    """Coordenada 5D validada da GuruMatrix.

    Coordenada ausente permanece None.
    Niveis 8..13 ficam em `nivel_estendido`, mantendo `hermeneutica=None`.
    `padroes_parser` registra eixos preenchidos apenas pelo padrao do parser.
    """

    ontologia: Optional[int] = None
    campo: Optional[int] = None
    hermeneutica: Optional[int] = None
    tempo: Optional[int] = None
    paradigma: Optional[str] = None
    nivel_estendido: Optional[str] = None
    padroes_parser: Tuple[str, ...] = ()

    @classmethod
    def criar(
        cls,
        ontologia: Any = None,
        campo: Any = None,
        hermeneutica: Any = None,
        tempo: Any = None,
        paradigma: Any = None,
        nivel_estendido: Optional[str] = None,
        padroes_parser: Iterable[str] = (),
        lineno: Optional[int] = None,
    ) -> "Coordenada5D":
        i = validar_ontologia(ontologia, lineno=lineno)
        j = validar_campo(campo, lineno=lineno)
        k, est = validar_hermeneutica(hermeneutica, lineno=lineno)
        if nivel_estendido is not None:
            k_extra, est_extra = validar_hermeneutica(nivel_estendido, lineno=lineno)
            if k_extra is not None:
                raise ErroGuruMatrix(
                    f"nivel '{nivel_estendido}' pertence a matriz (1 a 7), "
                    f"nao a nivel_estendido{_sufixo_linha(lineno)}"
                )
            if k is not None:
                raise ErroGuruMatrix(
                    f"coordenada nao pode ter hermeneutica e nivel_estendido "
                    f"simultaneamente{_sufixo_linha(lineno)}"
                )
            est = est_extra
        t = validar_tempo(tempo, lineno=lineno)
        par = validar_paradigma(paradigma, lineno=lineno)
        padroes = tuple(sorted({normalizar_rotulo(p) for p in padroes_parser}))
        return cls(
            ontologia=i,
            campo=j,
            hermeneutica=k,
            tempo=t,
            paradigma=par,
            nivel_estendido=est,
            padroes_parser=padroes,
        )

    def chave(self) -> ChaveCelula:
        return (
            self.ontologia,
            self.campo,
            self.hermeneutica,
            self.tempo,
            self.paradigma,
        )

    def vazia(self) -> bool:
        return (
            self.ontologia is None
            and self.campo is None
            and self.hermeneutica is None
            and self.tempo is None
            and self.paradigma is None
            and self.nivel_estendido is None
        )

    def rotulos(self) -> Dict[str, Optional[str]]:
        return {
            "ontologia": (
                indice_para_rotulo("ontologia", self.ontologia)
                if self.ontologia is not None
                else None
            ),
            "campo": (
                indice_para_rotulo("campo", self.campo)
                if self.campo is not None
                else None
            ),
            "hermeneutica": (
                indice_para_rotulo("hermeneutica", self.hermeneutica)
                if self.hermeneutica is not None
                else None
            ),
            "tempo": (
                indice_para_rotulo("tempo", self.tempo)
                if self.tempo is not None
                else None
            ),
            "paradigma": self.paradigma,
            "nivel_estendido": (
                _ESTENDIDO_POR_INDICE[_ESTENDIDO_POR_ROTULO[self.nivel_estendido]][1]
                if self.nivel_estendido is not None
                else None
            ),
        }

    def para_dict(self, incluir_rotulos: bool = True) -> Dict[str, Any]:
        dados: Dict[str, Any] = {
            "ontologia": self.ontologia,
            "campo": self.campo,
            "hermeneutica": self.hermeneutica,
            "tempo": self.tempo,
            "paradigma": self.paradigma,
            "nivel_estendido": self.nivel_estendido,
            "padroes_parser": list(self.padroes_parser),
        }
        if incluir_rotulos:
            dados["rotulos"] = self.rotulos()
        return dados

    @classmethod
    def de_dict(
        cls, dados: Dict[str, Any], lineno: Optional[int] = None
    ) -> "Coordenada5D":
        if not isinstance(dados, dict):
            raise ErroGuruMatrix(
                f"coordenada invalida: esperado objeto{_sufixo_linha(lineno)}"
            )
        chaves_permitidas = {
            "ontologia",
            "campo",
            "hermeneutica",
            "tempo",
            "paradigma",
            "nivel_estendido",
            "padroes_parser",
            "rotulos",
        }
        desconhecidas = set(dados.keys()) - chaves_permitidas
        if desconhecidas:
            lista = ", ".join(sorted(desconhecidas))
            raise ErroGuruMatrix(
                f"campos desconhecidos na coordenada: {lista}{_sufixo_linha(lineno)}"
            )
        padroes = dados.get("padroes_parser", ())
        if not isinstance(padroes, (list, tuple)) or any(
            not isinstance(p, str) for p in padroes
        ):
            raise ErroGuruMatrix(
                f"padroes_parser deve ser lista de textos{_sufixo_linha(lineno)}"
            )
        return cls.criar(
            ontologia=dados.get("ontologia"),
            campo=dados.get("campo"),
            hermeneutica=dados.get("hermeneutica"),
            tempo=dados.get("tempo"),
            paradigma=dados.get("paradigma"),
            nivel_estendido=dados.get("nivel_estendido"),
            padroes_parser=padroes,
            lineno=lineno,
        )


COORDENADA_VAZIA = Coordenada5D()


@dataclass(frozen=True)
class RegistroMatriz:
    """Entrada armazenada em uma celula da GuruMatrix esparsa."""

    coordenada: Coordenada5D
    linha: int
    tipo_no: str
    nome: Optional[str] = None
    raiz: Optional[str] = None
    contextos: Tuple[str, ...] = ()

    def para_dict(self) -> Dict[str, Any]:
        return {
            "linha": self.linha,
            "tipo_no": self.tipo_no,
            "nome": self.nome,
            "raiz": self.raiz,
            "contextos": list(self.contextos),
            "coordenada": self.coordenada.para_dict(incluir_rotulos=True),
        }


class GuruMatrix:
    """Matriz esparsa 5D para classificacao, consulta e rastreio semantico."""

    def __init__(self) -> None:
        self._celulas: Dict[ChaveCelula, List[RegistroMatriz]] = {}
        self._registros: List[RegistroMatriz] = []
        self._paradigmas: Dict[str, int] = {}

    @property
    def registros(self) -> Tuple[RegistroMatriz, ...]:
        return tuple(self._registros)

    @property
    def celulas_ocupadas(self) -> int:
        return len(self._celulas)

    @property
    def paradigmas(self) -> Dict[str, int]:
        """Mapa de paradigmas observados para indice 1-based."""
        return dict(self._paradigmas)

    def indice_paradigma(self, paradigma: str) -> int:
        """Retorna o indice 1-based de um paradigma registrado na matriz."""
        norm = validar_paradigma(paradigma)
        assert norm is not None
        if norm not in self._paradigmas:
            raise ErroGuruMatrix(f"paradigma '{paradigma}' nao registrado na matriz")
        return self._paradigmas[norm]

    def _registrar_paradigma(self, paradigma: Optional[str]) -> None:
        if paradigma is not None and paradigma not in self._paradigmas:
            self._paradigmas[paradigma] = len(self._paradigmas) + 1

    def inserir(
        self,
        coordenada: Coordenada5D,
        linha: int,
        tipo_no: str,
        nome: Optional[str] = None,
        raiz: Optional[str] = None,
        contextos: Iterable[str] = (),
    ) -> RegistroMatriz:
        """Insere um registro na celula esparsa correspondente a coordenada."""
        if not isinstance(coordenada, Coordenada5D):
            raise ErroGuruMatrix("esperada uma Coordenada5D validada")
        self._registrar_paradigma(coordenada.paradigma)
        reg = RegistroMatriz(
            coordenada=coordenada,
            linha=int(linha),
            tipo_no=str(tipo_no),
            nome=nome,
            raiz=raiz,
            contextos=tuple(contextos),
        )
        chave = coordenada.chave()
        self._celulas.setdefault(chave, []).append(reg)
        self._registros.append(reg)
        return reg

    def consultar_celula(
        self,
        ontologia: Any = None,
        campo: Any = None,
        hermeneutica: Any = None,
        tempo: Any = None,
        paradigma: Any = None,
    ) -> List[RegistroMatriz]:
        """Consulta exata por uma celula 5D (i, j, k, t, l)."""
        coord = Coordenada5D.criar(
            ontologia=ontologia,
            campo=campo,
            hermeneutica=hermeneutica,
            tempo=tempo,
            paradigma=paradigma,
        )
        return list(self._celulas.get(coord.chave(), ()))

    def consultar_plano(
        self,
        ontologia: Any = _NAO_FILTRAR,
        campo: Any = _NAO_FILTRAR,
        hermeneutica: Any = _NAO_FILTRAR,
        tempo: Any = _NAO_FILTRAR,
        paradigma: Any = _NAO_FILTRAR,
        nivel_estendido: Any = _NAO_FILTRAR,
    ) -> List[RegistroMatriz]:
        """Consulta por plano/fatia: eixos omitidos atuam como curinga.

        Passar `None` explicitamente filtra registros em que aquele eixo esta ausente.
        """
        f_i = _NAO_FILTRAR
        f_j = _NAO_FILTRAR
        f_k = _NAO_FILTRAR
        f_t = _NAO_FILTRAR
        f_l = _NAO_FILTRAR
        f_est = _NAO_FILTRAR

        if ontologia is not _NAO_FILTRAR:
            f_i = validar_ontologia(ontologia)
        if campo is not _NAO_FILTRAR:
            f_j = validar_campo(campo)
        if hermeneutica is not _NAO_FILTRAR:
            k_val, est_val = validar_hermeneutica(hermeneutica)
            if est_val is not None:
                f_k = None
                f_est = est_val
            else:
                f_k = k_val
        if tempo is not _NAO_FILTRAR:
            f_t = validar_tempo(tempo)
        if paradigma is not _NAO_FILTRAR:
            f_l = validar_paradigma(paradigma)
        if nivel_estendido is not _NAO_FILTRAR:
            if nivel_estendido is None:
                f_est = None
            else:
                k_val, est_val = validar_hermeneutica(nivel_estendido)
                if k_val is not None:
                    raise ErroGuruMatrix(
                        f"nivel '{nivel_estendido}' esta na matriz (1 a 7), "
                        "use o filtro hermeneutica"
                    )
                f_est = est_val

        resultado: List[RegistroMatriz] = []
        for reg in self._registros:
            c = reg.coordenada
            if f_i is not _NAO_FILTRAR and c.ontologia != f_i:
                continue
            if f_j is not _NAO_FILTRAR and c.campo != f_j:
                continue
            if f_k is not _NAO_FILTRAR and c.hermeneutica != f_k:
                continue
            if f_t is not _NAO_FILTRAR and c.tempo != f_t:
                continue
            if f_l is not _NAO_FILTRAR and c.paradigma != f_l:
                continue
            if f_est is not _NAO_FILTRAR and c.nivel_estendido != f_est:
                continue
            resultado.append(reg)
        return resultado

    def para_dict(self) -> Dict[str, Any]:
        """Exporta estrutura completa da matriz esparsa como dicionario."""
        celulas_lista = []
        for chave, regs in self._celulas.items():
            celulas_lista.append(
                {
                    "chave": list(chave),
                    "quantidade": len(regs),
                    "registros": [r.para_dict() for r in regs],
                }
            )
        return {
            "versao": "GuruMatrix[5D]",
            "eixos": {
                "ontologia": [
                    {"indice": i, "canonico": c, "rotulo": r}
                    for i, c, r in EIXO_ONTOLOGIA
                ],
                "campo": [
                    {"indice": i, "canonico": c, "rotulo": r} for i, c, r in EIXO_CAMPO
                ],
                "hermeneutica": [
                    {"indice": i, "canonico": c, "rotulo": r}
                    for i, c, r in EIXO_HERMENEUTICA
                ],
                "niveis_estendidos": [
                    {"indice": i, "canonico": c, "rotulo": r}
                    for i, c, r in NIVEIS_ESTENDIDOS
                ],
                "tempo": [
                    {"indice": i, "canonico": c, "rotulo": r} for i, c, r in EIXO_TEMPO
                ],
                "paradigma": "aberto",
            },
            "paradigmas_observados": dict(self._paradigmas),
            "total_registros": len(self._registros),
            "celulas_ocupadas": len(self._celulas),
            "celulas": celulas_lista,
            "registros": [r.para_dict() for r in self._registros],
        }

    def formatar_json(self, indent: int = 2) -> str:
        """Serializa a matriz em JSON UTF-8 legivel."""
        return json.dumps(self.para_dict(), ensure_ascii=False, indent=indent)

    def formatar_tabela(self, registros: Optional[List[RegistroMatriz]] = None) -> str:
        """Formata registros (ou toda a matriz) como tabela textual alinhada."""
        itens = self._registros if registros is None else registros
        cabecalhos = (
            "Linha",
            "No",
            "Nome",
            "i:Ontologia",
            "j:Campo",
            "k:Hermeneutica",
            "t:Tempo",
            "l:Paradigma",
            "Estendido",
        )
        linhas_dados: List[Tuple[str, ...]] = []
        for reg in itens:
            c = reg.coordenada
            rot = c.rotulos()
            s_i = f"{c.ontologia}:{rot['ontologia']}" if c.ontologia else "-"
            s_j = f"{c.campo}:{rot['campo']}" if c.campo else "-"
            s_k = f"{c.hermeneutica}:{rot['hermeneutica']}" if c.hermeneutica else "-"
            s_t = f"{c.tempo}:{rot['tempo']}" if c.tempo else "-"
            s_l = c.paradigma if c.paradigma else "-"
            s_est = rot["nivel_estendido"] if rot["nivel_estendido"] else "-"
            linhas_dados.append(
                (
                    str(reg.linha),
                    reg.tipo_no,
                    reg.nome or "-",
                    s_i,
                    s_j,
                    s_k,
                    s_t,
                    s_l,
                    s_est,
                )
            )

        larguras = [len(h) for h in cabecalhos]
        for row in linhas_dados:
            for idx, col in enumerate(row):
                if len(col) > larguras[idx]:
                    larguras[idx] = len(col)

        def _fmt_row(cols: Tuple[str, ...]) -> str:
            return " | ".join(col.ljust(larguras[idx]) for idx, col in enumerate(cols))

        sep = "-+-".join("-" * w for w in larguras)
        saida = [_fmt_row(cabecalhos), sep]
        if linhas_dados:
            saida.extend(_fmt_row(row) for row in linhas_dados)
        else:
            saida.append("(nenhum registro)")
        saida.append(
            f"\nTotal: {len(linhas_dados)} registro(s) | "
            f"Celulas ocupadas na matriz: {len(self._celulas)}"
        )
        return "\n".join(saida)


# ============================================================
# 4. EXTRACAO A PARTIR DA AST (DISTINGUINDO DECLARADO VS PADRAO)
# ============================================================


def extrair_coordenada_bloco(bloco: Bloco) -> Coordenada5D:
    """Extrai e valida a Coordenada5D de um Bloco, separando declarado de padrao.

    Limite do parser atual (a38acef):
    - `Bloco.gm_paradigma` recebe 'imperativo' por padrao, mas `Sobrescrita.paradigma`
      so e preenchido quando declarado no codigo; portanto e possivel distinguir com
      precisao paradigma declarado de padrao.
    - `Bloco.gm_tempo` recebe sempre 'compilacao' por padrao, e `Sobrescrita` ainda
      nao possui atributo `tempo`. Caso um parser futuro preencha `sobrescrita.tempo`,
      ele sera tratado como declarado; caso contrario, `gm_tempo == 'compilacao'` em
      Bloco e reconhecido como padrao do parser e mantido ausente na coordenada.
    """
    sob = bloco.sobrescrita
    linha = (sob.lineno if sob and sob.lineno else bloco.lineno) or 0
    padroes: List[str] = []

    if sob is not None:
        raw_ont = sob.ontologia if sob.ontologia is not None else bloco.gm_ontologia
        raw_campo = sob.clave if sob.clave is not None else bloco.gm_campo
        raw_herm = sob.nivel if sob.nivel is not None else bloco.gm_hermeneutica
        sob_tempo = getattr(sob, "tempo", None)
        sob_paradigma = getattr(sob, "paradigma", None)
    else:
        raw_ont = bloco.gm_ontologia
        raw_campo = bloco.gm_campo
        raw_herm = bloco.gm_hermeneutica
        sob_tempo = None
        sob_paradigma = None

    if sob_tempo is not None:
        raw_tempo = sob_tempo
    elif bloco.gm_tempo is not None and (
        isinstance(bloco.gm_tempo, str)
        and normalizar_rotulo(bloco.gm_tempo) == _PARSER_DEFAULT_TEMPO
    ):
        raw_tempo = None
        padroes.append("tempo")
    else:
        raw_tempo = bloco.gm_tempo

    if sob_paradigma is not None:
        raw_paradigma = sob_paradigma
    elif bloco.gm_paradigma is not None and (
        isinstance(bloco.gm_paradigma, str)
        and normalizar_rotulo(bloco.gm_paradigma) == _PARSER_DEFAULT_PARADIGMA
    ):
        raw_paradigma = None
        padroes.append("paradigma")
    else:
        raw_paradigma = bloco.gm_paradigma

    return Coordenada5D.criar(
        ontologia=raw_ont,
        campo=raw_campo,
        hermeneutica=raw_herm,
        tempo=raw_tempo,
        paradigma=raw_paradigma,
        padroes_parser=padroes,
        lineno=linha,
    )


def extrair_coordenada_no(
    no: Node, herdada: Optional[Coordenada5D] = None
) -> Coordenada5D:
    """Extrai Coordenada5D de um no comum da AST, respeitando coordenada herdada."""
    if isinstance(no, Bloco):
        return extrair_coordenada_bloco(no)

    if herdada is not None:
        # Filhos de Bloco herdam a coordenada validada do bloco; so sobrescreve se
        # o proprio no trouxer um valor diferente do padrao propagado pelo parser.
        return herdada

    linha = getattr(no, "lineno", 0) or 0
    if (
        no.gm_ontologia is None
        and no.gm_campo is None
        and no.gm_hermeneutica is None
        and no.gm_tempo is None
        and no.gm_paradigma is None
    ):
        return COORDENADA_VAZIA

    return Coordenada5D.criar(
        ontologia=no.gm_ontologia,
        campo=no.gm_campo,
        hermeneutica=no.gm_hermeneutica,
        tempo=no.gm_tempo,
        paradigma=no.gm_paradigma,
        lineno=linha,
    )


def _nome_do_no(no: Node) -> Optional[str]:
    for attr in ("nome", "alvo", "variavel", "metodo"):
        val = getattr(no, attr, None)
        if isinstance(val, str) and val:
            return val
    return None


def extrair_matriz(ast: Node) -> GuruMatrix:
    """Percorre uma AST GuruDev, valida todas as coordenadas e popula uma GuruMatrix."""
    if ast is None:
        raise ErroGuruMatrix("AST vazia (linha 0)")
    matriz = GuruMatrix()

    def _visitar_lista(nos: List[Node], herdada: Optional[Coordenada5D]) -> None:
        for item in nos:
            if isinstance(item, Node):
                _visitar(item, herdada)

    def _visitar(no: Node, herdada: Optional[Coordenada5D]) -> None:
        if isinstance(no, Bloco):
            coord = extrair_coordenada_bloco(no)
            sob = no.sobrescrita
            matriz.inserir(
                coordenada=coord,
                linha=no.lineno,
                tipo_no="Bloco",
                nome=None,
                raiz=sob.raiz if sob else None,
                contextos=sob.contextos if sob else (),
            )
            _visitar_lista(no.codigo, coord)
            return

        tipo = type(no).__name__
        if tipo == "Programa":
            _visitar_lista(getattr(no, "elementos", []), None)
            return

        coord = extrair_coordenada_no(no, herdada=herdada)
        matriz.inserir(
            coordenada=coord,
            linha=getattr(no, "lineno", 0) or 0,
            tipo_no=tipo,
            nome=_nome_do_no(no),
        )

        # Descer em corpos estruturais (funcoes, blocos de controle, serie, etc.)
        for campo_corpo in (
            "corpo",
            "corpo_verdadeiro",
            "membros",
        ):
            filhos = getattr(no, campo_corpo, None)
            if isinstance(filhos, list):
                _visitar_lista(filhos, coord)

        falso = getattr(no, "corpo_falso", None)
        if isinstance(falso, Node):
            _visitar(falso, coord)
        elif isinstance(falso, list):
            _visitar_lista(falso, coord)

    _visitar(ast, None)
    return matriz
