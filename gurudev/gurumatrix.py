"""
GuruMatrix[i][j][k][t][l] — eixos, validacao, indices e matriz esparsa.

Nesta versao a GuruMatrix classifica, consulta e rastreia. Ela nunca muda o
resultado de um programa: nada aqui e consultado durante a execucao.

Eixos (docs/GURU_MATRIX5D.md e decisoes do autor):

- i: 10 categorias ontologicas de Aristoteles;
- j: 10 campos do saber e relacoes semanticas. "espiritual" equivale a
  Tradicao Espiritual; "geral" significa sem campo definido (j ausente);
- k: 7 niveis hermeneuticos. Os niveis 8 a 13 sao aceitos como anotacao e
  ficam fora da matriz (k ausente);
- t: 5 tempos de execucao;
- l: lista aberta de paradigmas e linguagens-alvo.

Regras:

- os indices contam a partir de 1;
- coordenada ausente fica ausente (None): nenhum valor e inventado. Os
  padroes que a AST carrega em gm_tempo e gm_paradigma sao legado e nao
  entram aqui: vale so o que a sobrescrita declara;
- valor fora dos eixos e erro, com a linha.
"""

import unicodedata
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .ast_nodes import (
    Bloco,
    DeclaracaoVariavel,
    DefinicaoClasse,
    DefinicaoFuncao,
)
from .erros import GuruDevError

# ============================================================
# EIXOS
# ============================================================

EIXO_I = (
    "substancia",
    "quantidade",
    "qualidade",
    "relacao",
    "lugar",
    "tempo",
    "situacao",
    "condicao",
    "acao",
    "paixao",
)
# GURU_MATRIX5D.md: Condicao (Ter), Acao (Fazer), Paixao (Sofrer)
SINONIMOS_I = {"ter": "condicao", "fazer": "acao", "sofrer": "paixao"}

EIXO_J = (
    "arte",
    "ciencia",
    "filosofia",
    "tradicao_espiritual",
    "similitude",
    "homologia",
    "equivalencia",
    "simetria",
    "equilibrio",
    "compensacao",
)
SINONIMOS_J = {"espiritual": "tradicao_espiritual"}
# "geral" e aceito e significa sem campo definido: j fica ausente.
SEM_CAMPO = "geral"
# As seis relacoes de interoperabilidade semantica ocupam j = 5..10.
RELACOES_SEMANTICAS = EIXO_J[4:]

EIXO_K = (
    "literal",
    "alegorico",
    "moral",
    "mistico",
    "funcional",
    "estetico",
    "ontologico",
)
# Niveis 8 a 13: aceitos como anotacao, fora da matriz.
NIVEIS_ANOTACAO = (
    "holistico",
    "matematico",
    "simbolico",
    "parabolico",
    "historico",
    "linguistico",
)

EIXO_T = (
    "compilacao",
    "interpretacao",
    "execucao_linear",
    "execucao_paralela",
    "visualizacao",
)
# GURU_MATRIX5D.md escreve o quinto tempo como "Visualizacao/Educacao".
SINONIMOS_T = {"visualizacao_educacao": "visualizacao"}

# Eixo l: lista aberta. Os seis primeiros sao os citados em
# GURU_MATRIX5D.md, nessa ordem; os demais recebem indice pela ordem em que
# aparecem em cada matriz.
PARADIGMAS_INICIAIS = (
    "orientado_a_objetos",
    "funcional",
    "imperativo",
    "python",
    "lua",
    "javascript",
)

EIXOS = ("i", "j", "k", "t", "l")
NOMES_DOS_EIXOS = {
    "i": "categoria ontologica",
    "j": "campo do saber ou relacao semantica",
    "k": "nivel hermeneutico",
    "t": "tempo de execucao",
    "l": "paradigma ou linguagem-alvo",
}
# Atributo da sobrescrita que alimenta cada eixo.
ATRIBUTO_DO_EIXO = {
    "i": "ontologia",
    "j": "clave",
    "k": "nivel",
    "t": "tempo",
    "l": "paradigma",
}
_ESCRITA_DO_ATRIBUTO = {"ontologia": "ont"}
_FECHADOS = {
    "i": (EIXO_I, SINONIMOS_I),
    "j": (EIXO_J, SINONIMOS_J),
    "k": (EIXO_K, {}),
    "t": (EIXO_T, SINONIMOS_T),
}


class ErroDeEixo(GuruDevError):
    """Valor que nao pertence ao eixo da GuruMatrix."""

    def __init__(self, mensagem, eixo=None, valor=None, linha=None, arquivo=None):
        super().__init__(mensagem)
        self.eixo = eixo
        self.valor = valor
        self.linha = linha
        self.arquivo = arquivo


def normalizar(rotulo) -> str:
    """Minusculas, sem acento, com `_` no lugar de espaco, hifen e barra."""
    if not isinstance(rotulo, str):
        raise ErroDeEixo(f"rotulo de eixo deve ser texto, recebeu {rotulo!r}")
    sem_acento = unicodedata.normalize("NFD", rotulo.strip().lower())
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    for separador in (" ", "-", "/"):
        sem_acento = sem_acento.replace(separador, "_")
    while "__" in sem_acento:
        sem_acento = sem_acento.replace("__", "_")
    return sem_acento


def _conferir_eixo(eixo):
    if eixo not in EIXOS:
        raise ErroDeEixo(f"eixo desconhecido: {eixo!r}; use i, j, k, t ou l", eixo=eixo)


def _sufixo(linha):
    return f" (linha {linha})" if linha else ""


def canonico(eixo, rotulo, linha=None) -> Optional[str]:
    """Rotulo canonico do valor no eixo, ou None quando o valor e ausente.

    Levanta ErroDeEixo, com a linha, se o valor nao pertence ao eixo.
    `None` entra e sai como ausente. No eixo j, "geral" e ausente; no eixo k,
    os niveis 8 a 13 sao ausentes (use `anotacao_de_nivel` para reconhece-los).
    """
    _conferir_eixo(eixo)
    if rotulo is None:
        return None
    valor = normalizar(rotulo)
    if not valor:
        raise ErroDeEixo(
            f"valor vazio no eixo {eixo}{_sufixo(linha)}", eixo, rotulo, linha
        )
    if eixo == "l":
        return valor
    if eixo == "j" and valor == SEM_CAMPO:
        return None
    if eixo == "k" and valor in NIVEIS_ANOTACAO:
        return None
    rotulos, sinonimos = _FECHADOS[eixo]
    valor = sinonimos.get(valor, valor)
    if valor in rotulos:
        return valor
    aceitos = ", ".join(rotulos)
    extra = ""
    if eixo == "j":
        extra = f"; ou {SEM_CAMPO} (sem campo definido)"
    elif eixo == "k":
        extra = "; ou, como anotacao fora da matriz: " + ", ".join(NIVEIS_ANOTACAO)
    atributo = ATRIBUTO_DO_EIXO[eixo]
    atributo = _ESCRITA_DO_ATRIBUTO.get(atributo, atributo)
    raise ErroDeEixo(
        f'{atributo}="{rotulo}" esta fora do eixo {eixo} da GuruMatrix '
        f"({NOMES_DOS_EIXOS[eixo]}){_sufixo(linha)}. Valores aceitos: {aceitos}{extra}",
        eixo,
        rotulo,
        linha,
    )


def anotacao_de_nivel(rotulo) -> Optional[str]:
    """Nivel 8 a 13 (anotacao fora da matriz), ou None."""
    if rotulo is None:
        return None
    valor = normalizar(rotulo)
    return valor if valor in NIVEIS_ANOTACAO else None


class Paradigmas:
    """Eixo l: lista aberta, com indices a partir de 1."""

    def __init__(self, iniciais=PARADIGMAS_INICIAIS):
        self._rotulos = list(iniciais)

    def indice(self, rotulo, registrar=True) -> Optional[int]:
        valor = canonico("l", rotulo)
        if valor is None:
            return None
        if valor not in self._rotulos:
            if not registrar:
                return None
            self._rotulos.append(valor)
        return self._rotulos.index(valor) + 1

    def rotulo(self, indice) -> str:
        if isinstance(indice, bool) or not isinstance(indice, int):
            raise ErroDeEixo(f"indice do eixo l deve ser Int, recebeu {indice!r}", "l")
        if not 1 <= indice <= len(self._rotulos):
            raise ErroDeEixo(
                f"indice {indice} fora do eixo l (1 a {len(self._rotulos)})",
                "l",
                indice,
            )
        return self._rotulos[indice - 1]

    def rotulos(self) -> Tuple[str, ...]:
        return tuple(self._rotulos)

    def __len__(self):
        return len(self._rotulos)


def indice_de(eixo, rotulo, linha=None, paradigmas=None) -> Optional[int]:
    """Indice (a partir de 1) do rotulo no eixo, ou None se ausente."""
    valor = canonico(eixo, rotulo, linha)
    if valor is None:
        return None
    if eixo == "l":
        return (paradigmas or Paradigmas()).indice(valor)
    return _FECHADOS[eixo][0].index(valor) + 1


def rotulo_de(eixo, indice, paradigmas=None) -> str:
    """Rotulo canonico do indice (a partir de 1) no eixo."""
    _conferir_eixo(eixo)
    if eixo == "l":
        return (paradigmas or Paradigmas()).rotulo(indice)
    rotulos = _FECHADOS[eixo][0]
    if isinstance(indice, bool) or not isinstance(indice, int):
        raise ErroDeEixo(
            f"indice do eixo {eixo} deve ser Int, recebeu {indice!r}", eixo
        )
    if not 1 <= indice <= len(rotulos):
        raise ErroDeEixo(
            f"indice {indice} fora do eixo {eixo} (1 a {len(rotulos)})", eixo, indice
        )
    return rotulos[indice - 1]


def tamanho_do_eixo(eixo, paradigmas=None) -> Optional[int]:
    """Quantidade de valores do eixo; None para o eixo l sem lista informada."""
    _conferir_eixo(eixo)
    if eixo == "l":
        return len(paradigmas) if paradigmas is not None else None
    return len(_FECHADOS[eixo][0])


# ============================================================
# COORDENADA
# ============================================================


@dataclass(frozen=True)
class Coordenada:
    """Posicao na GuruMatrix, em rotulos canonicos. None e ausente."""

    i: Optional[str] = None
    j: Optional[str] = None
    k: Optional[str] = None
    t: Optional[str] = None
    l: Optional[str] = None  # noqa: E741
    # Declaracoes aceitas que ficam fora da matriz, como (("nivel", "holistico"),)
    anotacoes: Tuple[Tuple[str, str], ...] = ()

    def rotulos(self) -> Tuple[Optional[str], ...]:
        return (self.i, self.j, self.k, self.t, self.l)

    def vazia(self) -> bool:
        return all(valor is None for valor in self.rotulos())

    def indices(self, paradigmas=None) -> Tuple[Optional[int], ...]:
        """(i, j, k, t, l) em indices a partir de 1; None onde e ausente."""
        paradigmas = paradigmas if paradigmas is not None else Paradigmas()
        return tuple(
            indice_de(eixo, valor, paradigmas=paradigmas)
            for eixo, valor in zip(EIXOS, self.rotulos())
        )

    def texto(self, paradigmas=None) -> str:
        """Ex.: GuruMatrix[9][2][7][-][3]"""
        partes = ("-" if n is None else str(n) for n in self.indices(paradigmas))
        return "GuruMatrix" + "".join(f"[{p}]" for p in partes)


def coordenada(
    i=None, j=None, k=None, t=None, l=None, linha=None  # noqa: E741
) -> Coordenada:
    """Monta a coordenada a partir de rotulos, validando cada eixo."""
    anotacoes = []
    if anotacao_de_nivel(k):
        anotacoes.append(("nivel", anotacao_de_nivel(k)))
    if j is not None and normalizar(j) == SEM_CAMPO:
        anotacoes.append(("clave", SEM_CAMPO))
    return Coordenada(
        i=canonico("i", i, linha),
        j=canonico("j", j, linha),
        k=canonico("k", k, linha),
        t=canonico("t", t, linha),
        l=canonico("l", l, linha),
        anotacoes=tuple(anotacoes),
    )


def coordenada_da_sobrescrita(sobrescrita) -> Coordenada:
    """Coordenada declarada na sobrescrita de um bloco.

    Levanta ErroDeEixo no primeiro valor fora dos eixos. Sem sobrescrita, a
    coordenada e toda ausente.
    """
    coord, problemas = _ler_sobrescrita(sobrescrita)
    if problemas:
        raise problemas[0]
    return coord


def _ler_sobrescrita(sobrescrita):
    """(coordenada com o que e valido, lista de ErroDeEixo)."""
    if sobrescrita is None:
        return Coordenada(), []
    valores, anotacoes, problemas = {}, [], []
    linhas = getattr(sobrescrita, "linhas", None) or {}
    for eixo in EIXOS:
        atributo = ATRIBUTO_DO_EIXO[eixo]
        declarado = getattr(sobrescrita, atributo, None)
        linha = linhas.get(atributo) or getattr(sobrescrita, "lineno", 0) or None
        try:
            valores[eixo] = canonico(eixo, declarado, linha)
        except ErroDeEixo as erro:
            problemas.append(erro)
            valores[eixo] = None
            continue
        if eixo == "k" and anotacao_de_nivel(declarado):
            anotacoes.append(("nivel", anotacao_de_nivel(declarado)))
        if eixo == "j" and declarado is not None and valores[eixo] is None:
            anotacoes.append(("clave", SEM_CAMPO))
    return Coordenada(anotacoes=tuple(anotacoes), **valores), problemas


# ============================================================
# MATRIZ ESPARSA
# ============================================================


@dataclass
class Entrada:
    """Elemento do programa classificado na matriz."""

    coordenada: Coordenada
    tipo: str  # bloco | funcao | classe | variavel
    nome: Optional[str] = None
    linha: int = 0
    arquivo: Optional[str] = None


@dataclass
class GuruMatrix:
    """Matriz esparsa: so as celulas ocupadas existem.

    A chave de cada celula e a tupla (i, j, k, t, l) de indices a partir de
    1, com None nos eixos ausentes. Entradas sem nenhuma coordenada ficam em
    `sem_coordenadas`, fora da matriz.
    """

    paradigmas: Paradigmas = field(default_factory=Paradigmas)
    celulas: Dict[tuple, List[Entrada]] = field(default_factory=dict)
    sem_coordenadas: List[Entrada] = field(default_factory=list)

    def adicionar(self, entrada: Entrada) -> Optional[tuple]:
        """Guarda a entrada e devolve a chave da celula (None se fora)."""
        if entrada.coordenada.vazia():
            self.sem_coordenadas.append(entrada)
            return None
        chave = entrada.coordenada.indices(self.paradigmas)
        self.celulas.setdefault(chave, []).append(entrada)
        return chave

    def entradas(self) -> List[Entrada]:
        """Todas as entradas classificadas, na ordem das celulas."""
        return [e for chave in self.chaves() for e in self.celulas[chave]]

    def chaves(self) -> List[tuple]:
        """Celulas ocupadas, em ordem (ausente vem antes de 1)."""
        return sorted(self.celulas, key=lambda c: tuple(n or 0 for n in c))

    def _indice(self, eixo, valor):
        """Aceita indice (a partir de 1), rotulo ou None (ausente)."""
        if valor is None:
            return None
        if isinstance(valor, bool):
            raise ErroDeEixo(f"valor invalido para o eixo {eixo}: {valor!r}", eixo)
        if isinstance(valor, int):
            rotulo_de(eixo, valor, self.paradigmas)  # confere os limites
            return valor
        if eixo == "l":
            return self.paradigmas.indice(valor, registrar=False) or 0
        return indice_de(eixo, valor)

    def celula(self, i=None, j=None, k=None, t=None, l=None):  # noqa: E741
        """Entradas da celula exata. Eixo omitido ou None conta como ausente."""
        chave = tuple(
            self._indice(eixo, valor) for eixo, valor in zip(EIXOS, (i, j, k, t, l))
        )
        return list(self.celulas.get(chave, ()))

    def plano(self, **fixos):
        """Entradas das celulas que tem os eixos informados com esses valores.

        Os eixos nao informados ficam livres: `plano(i="acao")` e o
        hiperplano i = 9; `plano(i="acao", j="ciencia", k=7)` e o plano t x l
        dessa posicao.
        """
        for eixo in fixos:
            _conferir_eixo(eixo)
        if not fixos:
            raise ErroDeEixo("plano() precisa de ao menos um eixo fixo")
        alvo = {eixo: self._indice(eixo, valor) for eixo, valor in fixos.items()}
        posicao = {eixo: n for n, eixo in enumerate(EIXOS)}
        achadas = []
        for chave in self.chaves():
            if all(chave[posicao[eixo]] == valor for eixo, valor in alvo.items()):
                achadas.extend(self.celulas[chave])
        return achadas

    def contagem(self, eixo_a, eixo_b):
        """{(indice em a, indice em b): quantidade}: projecao em dois eixos."""
        _conferir_eixo(eixo_a)
        _conferir_eixo(eixo_b)
        a, b = EIXOS.index(eixo_a), EIXOS.index(eixo_b)
        total = {}
        for chave, entradas in self.celulas.items():
            par = (chave[a], chave[b])
            total[par] = total.get(par, 0) + len(entradas)
        return total

    # ------------------------------------------------------------ saidas

    def _coordenada_json(self, coord):
        indices = coord.indices(self.paradigmas)
        return {
            eixo: None if n is None else {"indice": n, "rotulo": rotulo}
            for eixo, n, rotulo in zip(EIXOS, indices, coord.rotulos())
        }

    def _entrada_json(self, entrada):
        return {
            "arquivo": entrada.arquivo,
            "linha": entrada.linha,
            "tipo": entrada.tipo,
            "nome": entrada.nome,
            "coordenada": self._coordenada_json(entrada.coordenada),
            "anotacoes": {
                chave: valor for chave, valor in entrada.coordenada.anotacoes
            },
        }

    def para_dict(self, entradas=None):
        """Estrutura pronta para JSON. Indices a partir de 1; ausente e null."""
        if entradas is None:
            entradas = self.entradas()
        return {
            "matriz": "GuruMatrix[i][j][k][t][l]",
            "indices_a_partir_de": 1,
            "eixos": {
                "i": {"nome": NOMES_DOS_EIXOS["i"], "rotulos": list(EIXO_I)},
                "j": {
                    "nome": NOMES_DOS_EIXOS["j"],
                    "rotulos": list(EIXO_J),
                    "sem_campo": SEM_CAMPO,
                },
                "k": {
                    "nome": NOMES_DOS_EIXOS["k"],
                    "rotulos": list(EIXO_K),
                    "anotacoes_fora_da_matriz": list(NIVEIS_ANOTACAO),
                },
                "t": {"nome": NOMES_DOS_EIXOS["t"], "rotulos": list(EIXO_T)},
                "l": {
                    "nome": NOMES_DOS_EIXOS["l"],
                    "rotulos": list(self.paradigmas.rotulos()),
                    "lista_aberta": True,
                },
            },
            "celulas_ocupadas": [
                {"coordenada": list(chave), "entradas": len(self.celulas[chave])}
                for chave in self.chaves()
            ],
            "entradas": [self._entrada_json(e) for e in entradas],
            "sem_coordenadas": [
                {"arquivo": e.arquivo, "linha": e.linha, "tipo": e.tipo, "nome": e.nome}
                for e in self.sem_coordenadas
            ],
        }

    def tabela(self, entradas=None) -> str:
        """Tabela em texto: uma linha por entrada classificada."""
        if entradas is None:
            entradas = self.entradas()
        cabecalho = ["linha", "tipo", "nome", "i", "j", "k", "t", "l", "anotacoes"]
        linhas = []
        for entrada in entradas:
            indices = entrada.coordenada.indices(self.paradigmas)
            celulas = [
                "-" if n is None else f"{n} {rotulo}"
                for n, rotulo in zip(indices, entrada.coordenada.rotulos())
            ]
            anotacoes = ", ".join(f"{c}={v}" for c, v in entrada.coordenada.anotacoes)
            linhas.append(
                [str(entrada.linha), entrada.tipo, entrada.nome or "-"]
                + celulas
                + [anotacoes or "-"]
            )
        larguras = [
            max(len(linha[n]) for linha in [cabecalho] + linhas)
            for n in range(len(cabecalho))
        ]

        def formatar(linha):
            return "  ".join(c.ljust(w) for c, w in zip(linha, larguras)).rstrip()

        saida = [formatar(cabecalho), formatar(["-" * w for w in larguras])]
        saida.extend(formatar(linha) for linha in linhas)
        return "\n".join(saida)


# ============================================================
# PROGRAMA -> MATRIZ
# ============================================================

_TIPOS_DE_ENTRADA = (
    (DefinicaoFuncao, "funcao"),
    (DefinicaoClasse, "classe"),
    (DeclaracaoVariavel, "variavel"),
)


def _tipo_de_entrada(no):
    for classe, nome in _TIPOS_DE_ENTRADA:
        if isinstance(no, classe):
            return nome
    return None


def classificar(ast, arquivo=None, matriz=None):
    """(matriz, problemas) de um programa ja analisado.

    Cada bloco entra com a coordenada da sua sobrescrita; as funcoes, classes
    e variaveis declaradas no bloco herdam essa coordenada. O que esta fora
    de blocos vai para `sem_coordenadas`. `problemas` lista os ErroDeEixo
    (valores fora dos eixos), cada um com arquivo e linha; o valor invalido
    fica ausente na coordenada.
    """
    matriz = matriz if matriz is not None else GuruMatrix()
    problemas = []
    for elemento in getattr(ast, "elementos", []) or []:
        if isinstance(elemento, Bloco):
            coord, erros = _ler_sobrescrita(elemento.sobrescrita)
            for erro in erros:
                erro.arquivo = arquivo
                problemas.append(erro)
            raiz = getattr(elemento.sobrescrita, "raiz", None)
            linha = elemento.lineno or getattr(elemento.sobrescrita, "lineno", 0)
            matriz.adicionar(Entrada(coord, "bloco", raiz, linha, arquivo))
            membros = elemento.codigo
        else:
            coord, membros = Coordenada(), [elemento]
        for no in membros:
            tipo = _tipo_de_entrada(no)
            if tipo:
                matriz.adicionar(Entrada(coord, tipo, no.nome, no.lineno, arquivo))
    return matriz, problemas


def validar(ast, arquivo=None):
    """Lista de ErroDeEixo do programa (vazia se as coordenadas sao validas)."""
    return classificar(ast, arquivo)[1]
