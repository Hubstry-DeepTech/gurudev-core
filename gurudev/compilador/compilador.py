"""
GuruCompiler — Compilador de AST GuruDev para bytecode .gurub (maquina de pilha).

Converte programas GuruDev validos para representacao intermediaria anotada por
linha e coordenada 5D da GuruMatrix. Recusa explicitamente construtos fora do
escopo da GVM (classe, compensacao, importar, paralelo, subescrita e nos
desconhecidos) com mensagem contendo "não suportado" e a linha.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple, Union

from ..ast_nodes import (
    AcessoIndice,
    AcessoPropriedade,
    AnotacaoSemantica,
    ArrayLiteral,
    Atribuicao,
    AtribuicaoIndice,
    Bloco,
    BlocoAlternativa,
    BlocoCompensacao,
    BlocoDesempenho,
    BlocoErro,
    BlocoModulacao,
    BlocoPlastico,
    Break,
    ChamadaFuncao,
    ChamadaMetodo,
    Continue,
    DeclaracaoVariavel,
    DefinicaoClasse,
    DefinicaoFuncao,
    Enquanto,
    ExecucaoEm,
    ExecucaoParalelo,
    ExecucaoSerie,
    Identificador,
    Literal,
    ModulacaoAlvo,
    Node,
    ObjetoLiteral,
    OperacaoBinaria,
    OperacaoUnaria,
    Para,
    ParaCada,
    Programa,
    PropAtribuicao,
    Retorno,
    Se,
    SubescritaLinguagem,
)
from ..erros import GuruDevError
from ..gurumatrix import (
    COORDENADA_VAZIA,
    Coordenada5D,
    extrair_coordenada_bloco,
    extrair_coordenada_no,
)
from ..parser import parse_com_erros
from .gurub import (
    AUTORIA_PADRAO,
    GURUB_VERSAO,
    MAX_DIGITOS_INT,
    caminho_gurub_padrao,
    escrever_gurub,
    excede_limite_digitos_int,
)
from .ir import (
    OPERADORES_BINARIOS,
    OPERADORES_COMPARACAO,
    OPERADORES_UNARIOS,
    BlocoCodigo,
    Instrucao,
    ModuloGurub,
    ParametroIR,
)


class ErroCompilacao(GuruDevError):
    """Erro durante a compilacao de codigo GuruDev para .gurub."""


@dataclass
class _ContextoLaco:
    break_scope_depth: int
    continue_scope_depth: int
    break_iter_depth: int
    continue_iter_depth: int
    break_patches: List[int] = field(default_factory=list)
    continue_patches: List[int] = field(default_factory=list)


@dataclass
class _EstadoBloco:
    bloco: BlocoCodigo
    scope_depth: int = 0
    iter_depth: int = 0
    lacos: List[_ContextoLaco] = field(default_factory=list)


def _raiz_mutavel(destino: Any) -> Optional[str]:
    """Identifica o nome da variavel raiz de um caminho mutavel."""
    atual = destino
    while isinstance(atual, (AcessoIndice, AcessoPropriedade)):
        if isinstance(atual, AcessoIndice):
            atual = atual.alvo
        else:
            atual = atual.objeto
    if isinstance(atual, Identificador):
        return atual.nome
    if isinstance(atual, str):
        return atual
    return None


def _linha_do_no(no: Any, fallback: int = 0) -> int:
    """Devolve a melhor linha disponivel no no, seus filhos imediatos ou fallback."""
    if no is None:
        return fallback
    linha = getattr(no, "lineno", 0) or 0
    if linha > 0:
        return int(linha)
    for attr in ("valor", "condicao", "esquerda", "operando", "alvo", "objeto"):
        filho = getattr(no, attr, None)
        if isinstance(filho, Node):
            sub = _linha_do_no(filho, 0)
            if sub > 0:
                return sub
    return fallback


class Compilador:
    """Compila uma AST GuruDev em um ModuloGurub."""

    def __init__(
        self,
        fonte: Optional[str] = None,
        autoria: str = AUTORIA_PADRAO,
    ) -> None:
        self._fonte = fonte
        self._autoria = autoria
        self._coordenadas: List[Coordenada5D] = []
        self._mapa_coordenadas: Dict[Coordenada5D, int] = {}
        self._constantes: List[Any] = []
        self._mapa_constantes: Dict[Tuple[type, Any], int] = {}
        self._blocos: List[BlocoCodigo] = []
        self._pilha_estados: List[_EstadoBloco] = []
        self._coord_atual: Coordenada5D = COORDENADA_VAZIA
        self._linha_atual: int = 0

        # Garante coordenada vazia no indice 0
        self._registrar_coordenada(COORDENADA_VAZIA)

    @property
    def _estado(self) -> _EstadoBloco:
        return self._pilha_estados[-1]

    @property
    def _bloco_atual(self) -> BlocoCodigo:
        return self._estado.bloco

    def _registrar_coordenada(self, coord: Coordenada5D) -> int:
        idx = self._mapa_coordenadas.get(coord)
        if idx is None:
            idx = len(self._coordenadas)
            self._coordenadas.append(coord)
            self._mapa_coordenadas[coord] = idx
        return idx

    def _registrar_constante(self, valor: Any) -> int:
        chave = (type(valor), valor)
        idx = self._mapa_constantes.get(chave)
        if idx is None:
            idx = len(self._constantes)
            self._constantes.append(valor)
            self._mapa_constantes[chave] = idx
        return idx

    def _emitir(
        self,
        opcode: str,
        operando: Any = None,
        linha: int = 0,
        coord: Optional[Coordenada5D] = None,
    ) -> int:
        c = self._coord_atual if coord is None else coord
        cid = self._registrar_coordenada(c)
        linha_efetiva = int(linha or self._linha_atual or 0)
        if linha_efetiva > 0:
            self._linha_atual = linha_efetiva
        pc = len(self._bloco_atual.instrucoes)
        self._bloco_atual.instrucoes.append(
            Instrucao(
                opcode=opcode,
                operando=operando,
                linha=linha_efetiva,
                coordenada_id=cid,
            )
        )
        return pc

    def _remendar_salto(self, pc_salto: int, alvo: int) -> None:
        antiga = self._bloco_atual.instrucoes[pc_salto]
        self._bloco_atual.instrucoes[pc_salto] = Instrucao(
            opcode=antiga.opcode,
            operando=alvo,
            linha=antiga.linha,
            coordenada_id=antiga.coordenada_id,
        )

    def _pc_atual(self) -> int:
        return len(self._bloco_atual.instrucoes)

    def _erro_nao_suportado(self, recurso: str, no: Any) -> ErroCompilacao:
        linha = _linha_do_no(no, self._linha_atual)
        return ErroCompilacao(f"{recurso} não suportado na compilação (linha {linha})")

    def _novo_bloco(
        self,
        tipo: str,
        nome: str,
        parametros: Tuple[ParametroIR, ...] = (),
        tipo_retorno: Optional[str] = None,
        caso_gramatical: Optional[str] = None,
    ) -> BlocoCodigo:
        bloco = BlocoCodigo(
            id_bloco=len(self._blocos),
            tipo=tipo,
            nome=nome,
            parametros=parametros,
            tipo_retorno=tipo_retorno,
            caso_gramatical=caso_gramatical,
        )
        self._blocos.append(bloco)
        return bloco

    def compilar(self, ast: Node) -> ModuloGurub:
        """Compila a AST raiz e retorna ModuloGurub pronto para execucao ou gravacao."""
        if ast is None:
            raise ErroCompilacao("AST vazia (linha 0)")

        bloco_mod = self._novo_bloco("modulo", "<modulo>")
        self._pilha_estados.append(_EstadoBloco(bloco=bloco_mod))
        try:
            if isinstance(ast, Programa):
                for elem in ast.elementos:
                    self._compilar_stmt(elem)
            else:
                self._compilar_stmt(ast)
            linha_fim = getattr(ast, "lineno", 0) or 0
            if bloco_mod.instrucoes:
                linha_fim = bloco_mod.instrucoes[-1].linha
            self._emitir("HALT", linha=linha_fim)
        finally:
            self._pilha_estados.pop()

        return ModuloGurub(
            versao=GURUB_VERSAO,
            coordenadas=list(self._coordenadas),
            constantes=list(self._constantes),
            blocos=list(self._blocos),
            fonte=self._fonte,
            autoria=self._autoria,
        )

    # ============================================================
    # COMPILACAO DE ORACOES (STATEMENTS)
    # ============================================================

    def _verificar_nao_suportado(self, no: Node) -> None:
        if isinstance(no, DefinicaoClasse):
            raise self._erro_nao_suportado("classe", no)
        if isinstance(
            no, (BlocoCompensacao, BlocoErro, BlocoDesempenho, BlocoAlternativa)
        ):
            raise self._erro_nao_suportado("compensação", no)
        if isinstance(no, SubescritaLinguagem):
            raise self._erro_nao_suportado("subescrita", no)
        if isinstance(no, ExecucaoParalelo):
            raise self._erro_nao_suportado("paralelo", no)
        if isinstance(no, ExecucaoEm):
            raise self._erro_nao_suportado("bloco 'em'", no)
        if isinstance(no, (BlocoPlastico, BlocoModulacao, ModulacaoAlvo)):
            raise self._erro_nao_suportado(type(no).__name__, no)
        nome_cls = type(no).__name__.lower()
        if "import" in nome_cls:
            raise self._erro_nao_suportado("importar", no)

    def _compilar_stmt(self, no: Optional[Node]) -> None:
        if no is None:
            return
        self._verificar_nao_suportado(no)

        if isinstance(no, Bloco):
            self._compilar_bloco(no)
            return

        coord_anterior = self._coord_atual
        if self._coord_atual is COORDENADA_VAZIA:
            self._coord_atual = extrair_coordenada_no(no, herdada=None)
        try:
            if isinstance(no, AnotacaoSemantica):
                return
            if isinstance(no, DeclaracaoVariavel):
                self._compilar_declaracao(no)
                return
            if isinstance(no, DefinicaoFuncao):
                self._compilar_definicao_funcao(no)
                return
            if isinstance(no, Atribuicao):
                self._compilar_atribuicao(no)
                return
            if isinstance(no, PropAtribuicao):
                self._compilar_prop_atribuicao(no)
                return
            if isinstance(no, AtribuicaoIndice):
                self._compilar_atribuicao_indice(no)
                return
            if isinstance(no, Retorno):
                self._compilar_retorno(no)
                return
            if isinstance(no, Break):
                self._compilar_break(no)
                return
            if isinstance(no, Continue):
                self._compilar_continue(no)
                return
            if isinstance(no, Se):
                self._compilar_se(no)
                return
            if isinstance(no, Enquanto):
                self._compilar_enquanto(no)
                return
            if isinstance(no, Para):
                self._compilar_para(no)
                return
            if isinstance(no, ParaCada):
                self._compilar_para_cada(no)
                return
            if isinstance(no, ExecucaoSerie):
                for s in no.corpo:
                    self._compilar_stmt(s)
                return
            if isinstance(no, (ChamadaFuncao, ChamadaMetodo)):
                self._compilar_expr(no)
                self._emitir("POP", linha=no.lineno)
                return
            raise self._erro_nao_suportado(f"nó '{type(no).__name__}'", no)
        finally:
            self._coord_atual = coord_anterior

    def _compilar_bloco(self, bloco: Bloco) -> None:
        # Valida e extrai a coordenada 5D do bloco antes de emitir instrucoes
        coord = extrair_coordenada_bloco(bloco)
        if bloco.subescritas:
            raise self._erro_nao_suportado("subescrita", bloco.subescritas[0])
        if bloco.compensacao is not None:
            raise self._erro_nao_suportado("compensação", bloco.compensacao)
        if bloco.plastico is not None:
            raise self._erro_nao_suportado("bloco plástico", bloco.plastico)
        if bloco.modulacao is not None:
            raise self._erro_nao_suportado("bloco modulação", bloco.modulacao)

        coord_anterior = self._coord_atual
        linha_anterior = self._linha_atual
        self._coord_atual = coord
        if bloco.lineno:
            self._linha_atual = bloco.lineno
        try:
            for stmt in bloco.codigo:
                self._compilar_stmt(stmt)
        finally:
            self._coord_atual = coord_anterior
            self._linha_atual = linha_anterior

    def _compilar_declaracao(self, n: DeclaracaoVariavel) -> None:
        tem_valor = n.valor is not None
        eh_literal_nulo = isinstance(n.valor, Literal) and n.valor.tipo == "null"
        linha = _linha_do_no(n, self._linha_atual)
        if tem_valor:
            self._compilar_expr(n.valor)
        self._emitir(
            "DECL_VAR",
            {
                "nome": n.nome,
                "tipo": n.tipo,
                "constante": bool(n.constante),
                "caso": n.caso_gramatical,
                "tem_valor": tem_valor,
                "literal_nulo": eh_literal_nulo,
            },
            linha=linha,
        )

    def _compilar_atribuicao(self, n: Atribuicao) -> None:
        eh_literal_nulo = isinstance(n.valor, Literal) and n.valor.tipo == "null"
        self._compilar_expr(n.valor)
        self._emitir(
            "STORE_VAR",
            {
                "nome": n.alvo,
                "caso": n.caso_gramatical,
                "literal_nulo": eh_literal_nulo,
            },
            linha=n.lineno,
        )

    def _compilar_prop_atribuicao(self, n: PropAtribuicao) -> None:
        raiz = _raiz_mutavel(n.objeto)
        if raiz is not None:
            self._emitir("CHECK_IMMUTABLE", raiz, linha=n.lineno)
        if isinstance(n.objeto, Node):
            self._compilar_expr(n.objeto)
            origem: Optional[str] = None
        else:
            self._emitir("LOAD_VAR", n.objeto, linha=n.lineno)
            origem = n.objeto
        self._compilar_expr(n.valor)
        self._emitir(
            "STORE_PROP",
            {"propriedade": n.propriedade, "origem": origem},
            linha=n.lineno,
        )

    def _compilar_atribuicao_indice(self, n: AtribuicaoIndice) -> None:
        raiz = _raiz_mutavel(n.alvo)
        if raiz is not None:
            self._emitir("CHECK_IMMUTABLE", raiz, linha=n.lineno)
        self._compilar_expr(n.alvo)
        self._compilar_expr(n.indice)
        self._emitir("CHECK_INDEX_WRITE", linha=n.lineno)
        self._compilar_expr(n.valor)
        self._emitir("STORE_INDEX", linha=n.lineno)

    def _compilar_definicao_funcao(self, n: DefinicaoFuncao) -> None:
        params_ir: List[ParametroIR] = []
        for p in n.parametros:
            padrao_id: Optional[int] = None
            if p.valor_padrao is not None:
                bloco_pad = self._novo_bloco("padrao", f"{n.nome}.{p.nome}")
                self._pilha_estados.append(_EstadoBloco(bloco=bloco_pad))
                try:
                    self._compilar_expr(p.valor_padrao)
                    self._emitir("RETURN", linha=p.lineno or n.lineno)
                finally:
                    self._pilha_estados.pop()
                padrao_id = bloco_pad.id_bloco
            params_ir.append(
                ParametroIR(nome=p.nome, tipo=p.tipo, padrao_bloco=padrao_id)
            )

        bloco_fn = self._novo_bloco(
            "funcao",
            n.nome,
            parametros=tuple(params_ir),
            tipo_retorno=n.tipo_retorno,
            caso_gramatical=n.caso_gramatical,
        )
        self._pilha_estados.append(_EstadoBloco(bloco=bloco_fn))
        try:
            for stmt in n.corpo:
                self._compilar_stmt(stmt)
            idx_nulo = self._registrar_constante(None)
            self._emitir("LOAD", idx_nulo, linha=n.lineno)
            self._emitir("RETURN", linha=n.lineno)
        finally:
            self._pilha_estados.pop()

        self._emitir(
            "DECL_FUNC",
            {"bloco": bloco_fn.id_bloco, "caso": n.caso_gramatical},
            linha=n.lineno,
        )

    def _compilar_retorno(self, n: Retorno) -> None:
        if n.valor is not None:
            self._compilar_expr(n.valor)
        else:
            idx_nulo = self._registrar_constante(None)
            self._emitir("LOAD", idx_nulo, linha=n.lineno)
        self._emitir("RETURN", linha=n.lineno)

    def _compilar_break(self, n: Break) -> None:
        if not self._estado.lacos:
            self._emitir("FLOW_ERROR", "break fora de laco", linha=n.lineno)
            return
        laco = self._estado.lacos[-1]
        for _ in range(self._estado.scope_depth - laco.break_scope_depth):
            self._emitir("EXIT_SCOPE", linha=n.lineno)
        for _ in range(self._estado.iter_depth - laco.break_iter_depth):
            self._emitir("ITER_POP", linha=n.lineno)
        pc = self._emitir("JUMP", 0, linha=n.lineno)
        laco.break_patches.append(pc)

    def _compilar_continue(self, n: Continue) -> None:
        if not self._estado.lacos:
            self._emitir("FLOW_ERROR", "continue fora de laco", linha=n.lineno)
            return
        laco = self._estado.lacos[-1]
        for _ in range(self._estado.scope_depth - laco.continue_scope_depth):
            self._emitir("EXIT_SCOPE", linha=n.lineno)
        for _ in range(self._estado.iter_depth - laco.continue_iter_depth):
            self._emitir("ITER_POP", linha=n.lineno)
        pc = self._emitir("JUMP", 0, linha=n.lineno)
        laco.continue_patches.append(pc)

    def _compilar_corpo_em_escopo(self, stmts: List[Node], linha: int) -> None:
        self._emitir("ENTER_SCOPE", linha=linha)
        self._estado.scope_depth += 1
        try:
            for s in stmts:
                self._compilar_stmt(s)
        finally:
            self._estado.scope_depth -= 1
            self._emitir("EXIT_SCOPE", linha=linha)

    def _compilar_se(self, n: Se) -> None:
        self._compilar_expr(n.condicao)
        pc_falso = self._emitir("JUMP_IF_FALSE", 0, linha=n.lineno)
        self._compilar_corpo_em_escopo(n.corpo_verdadeiro, n.lineno)
        if n.corpo_falso is not None:
            pc_fim = self._emitir("JUMP", 0, linha=n.lineno)
            self._remendar_salto(pc_falso, self._pc_atual())
            if isinstance(n.corpo_falso, Se):
                self._compilar_se(n.corpo_falso)
            elif isinstance(n.corpo_falso, list):
                self._compilar_corpo_em_escopo(n.corpo_falso, n.lineno)
            self._remendar_salto(pc_fim, self._pc_atual())
        else:
            self._remendar_salto(pc_falso, self._pc_atual())

    def _compilar_enquanto(self, n: Enquanto) -> None:
        pc_cond = self._pc_atual()
        self._compilar_expr(n.condicao)
        pc_saida = self._emitir("JUMP_IF_FALSE", 0, linha=n.lineno)

        laco = _ContextoLaco(
            break_scope_depth=self._estado.scope_depth,
            continue_scope_depth=self._estado.scope_depth,
            break_iter_depth=self._estado.iter_depth,
            continue_iter_depth=self._estado.iter_depth,
        )
        self._estado.lacos.append(laco)
        try:
            self._compilar_corpo_em_escopo(n.corpo, n.lineno)
        finally:
            self._estado.lacos.pop()

        self._emitir("JUMP", pc_cond, linha=n.lineno)
        pc_fim = self._pc_atual()
        self._remendar_salto(pc_saida, pc_fim)
        for p in laco.break_patches:
            self._remendar_salto(p, pc_fim)
        for p in laco.continue_patches:
            self._remendar_salto(p, pc_cond)

    def _compilar_para(self, n: Para) -> None:
        self._emitir("ENTER_SCOPE", linha=n.lineno)
        self._estado.scope_depth += 1
        scope_para = self._estado.scope_depth
        try:
            self._compilar_stmt(n.inicializacao)
            pc_cond = self._pc_atual()
            self._compilar_expr(n.condicao)
            pc_saida = self._emitir("JUMP_IF_FALSE", 0, linha=n.lineno)

            laco = _ContextoLaco(
                break_scope_depth=scope_para,
                continue_scope_depth=scope_para,
                break_iter_depth=self._estado.iter_depth,
                continue_iter_depth=self._estado.iter_depth,
            )
            self._estado.lacos.append(laco)
            try:
                self._compilar_corpo_em_escopo(n.corpo, n.lineno)
            finally:
                self._estado.lacos.pop()

            pc_inc = self._pc_atual()
            self._compilar_stmt(n.incremento)
            self._emitir("JUMP", pc_cond, linha=n.lineno)

            pc_fim = self._pc_atual()
            self._remendar_salto(pc_saida, pc_fim)
            for p in laco.break_patches:
                self._remendar_salto(p, pc_fim)
            for p in laco.continue_patches:
                self._remendar_salto(p, pc_inc)
        finally:
            self._estado.scope_depth -= 1
            self._emitir("EXIT_SCOPE", linha=n.lineno)

    def _compilar_para_cada(self, n: ParaCada) -> None:
        self._emitir("LOAD_VAR", n.iteravel, linha=n.lineno)
        self._emitir("ITER_INIT", linha=n.lineno)
        iter_antes = self._estado.iter_depth
        self._estado.iter_depth += 1
        iter_laco = self._estado.iter_depth
        try:
            pc_proximo = self._pc_atual()
            pc_saida = self._emitir("ITER_NEXT", 0, linha=n.lineno)

            laco = _ContextoLaco(
                break_scope_depth=self._estado.scope_depth,
                continue_scope_depth=self._estado.scope_depth,
                break_iter_depth=iter_antes,
                continue_iter_depth=iter_laco,
            )
            self._estado.lacos.append(laco)
            self._emitir("ENTER_SCOPE", linha=n.lineno)
            self._estado.scope_depth += 1
            try:
                self._emitir(
                    "DECL_VAR",
                    {
                        "nome": n.variavel,
                        "tipo": "",
                        "constante": False,
                        "caso": None,
                        "tem_valor": True,
                        "literal_nulo": False,
                    },
                    linha=n.lineno,
                )
                for s in n.corpo:
                    self._compilar_stmt(s)
            finally:
                self._estado.scope_depth -= 1
                self._emitir("EXIT_SCOPE", linha=n.lineno)
                self._estado.lacos.pop()

            self._emitir("JUMP", pc_proximo, linha=n.lineno)
            pc_fim = self._pc_atual()
            self._remendar_salto(pc_saida, pc_fim)
            for p in laco.break_patches:
                self._remendar_salto(p, pc_fim)
            for p in laco.continue_patches:
                self._remendar_salto(p, pc_proximo)
        finally:
            self._estado.iter_depth -= 1

    # ============================================================
    # COMPILACAO DE EXPRESSOES (PRODUCOES DE VALOR)
    # ============================================================

    def _compilar_expr(self, no: Optional[Node]) -> None:
        if no is None:
            idx_nulo = self._registrar_constante(None)
            self._emitir("LOAD", idx_nulo, linha=0)
            return

        self._verificar_nao_suportado(no)

        if isinstance(no, Literal):
            if (
                isinstance(no.valor, int)
                and not isinstance(no.valor, bool)
                and excede_limite_digitos_int(no.valor)
            ):
                linha_lit = _linha_do_no(no, self._linha_atual)
                raise ErroCompilacao(
                    f"literal inteiro excede o limite de {MAX_DIGITOS_INT} dígitos "
                    f"(linha {linha_lit})"
                )
            idx = self._registrar_constante(no.valor)
            self._emitir("LOAD", idx, linha=no.lineno)
            return

        if isinstance(no, Identificador):
            self._emitir("LOAD_IDENT", no.nome, linha=no.lineno)
            return

        if isinstance(no, ArrayLiteral):
            for elem in no.elementos:
                self._compilar_expr(elem)
            self._emitir("BUILD_ARRAY", len(no.elementos), linha=no.lineno)
            return

        if isinstance(no, ObjetoLiteral):
            for chave, valor in zip(no.chaves, no.valores):
                self._compilar_expr(chave)
                self._compilar_expr(valor)
            self._emitir("BUILD_OBJECT", len(no.chaves), linha=no.lineno)
            return

        if isinstance(no, AcessoIndice):
            self._compilar_expr(no.alvo)
            self._compilar_expr(no.indice)
            self._emitir("LOAD_INDEX", linha=no.lineno)
            return

        if isinstance(no, AcessoPropriedade):
            if isinstance(no.objeto, Node):
                if isinstance(no.objeto, Identificador) and no.objeto.nome == "super":
                    self._emitir(
                        "LOAD_PROP_VAR",
                        {"objeto": "super", "propriedade": no.propriedade},
                        linha=no.lineno,
                    )
                else:
                    self._compilar_expr(no.objeto)
                    self._emitir("LOAD_PROP", no.propriedade, linha=no.lineno)
            else:
                self._emitir(
                    "LOAD_PROP_VAR",
                    {"objeto": no.objeto, "propriedade": no.propriedade},
                    linha=no.lineno,
                )
            return

        if isinstance(no, OperacaoBinaria):
            self._compilar_binaria(no)
            return

        if isinstance(no, OperacaoUnaria):
            if no.operador not in OPERADORES_UNARIOS:
                raise self._erro_nao_suportado(f"operador unário '{no.operador}'", no)
            self._compilar_expr(no.operando)
            self._emitir("UNARY_OP", no.operador, linha=no.lineno)
            return

        if isinstance(no, ChamadaFuncao):
            self._emitir(
                "RESOLVE_CALLABLE",
                {"nome": no.nome, "caso": no.caso_gramatical},
                linha=no.lineno,
            )
            for arg in no.argumentos:
                self._compilar_expr(arg)
            self._emitir(
                "CALL",
                {"argc": len(no.argumentos), "caso": no.caso_gramatical},
                linha=no.lineno,
            )
            return

        if isinstance(no, ChamadaMetodo):
            raiz = _raiz_mutavel(no.objeto)
            if isinstance(no.objeto, Node):
                eh_super_id = (
                    isinstance(no.objeto, Identificador) and no.objeto.nome == "super"
                )
                self._emitir(
                    "CHECK_METHOD_NAME",
                    {"metodo": no.metodo, "eh_id_super": eh_super_id},
                    linha=no.lineno,
                )
                self._compilar_expr(no.objeto)
                origem: Optional[str] = None
            else:
                self._emitir(
                    "LOAD_METHOD_RECEIVER",
                    {"objeto": no.objeto, "metodo": no.metodo},
                    linha=no.lineno,
                )
                origem = no.objeto
            for arg in no.argumentos:
                self._compilar_expr(arg)
            self._emitir(
                "CALL_METHOD",
                {
                    "metodo": no.metodo,
                    "argc": len(no.argumentos),
                    "raiz": raiz,
                    "origem": origem,
                },
                linha=no.lineno,
            )
            return

        raise self._erro_nao_suportado(f"expressão '{type(no).__name__}'", no)

    def _compilar_binaria(self, n: OperacaoBinaria) -> None:
        op = n.operador
        if op == "&&":
            self._compilar_expr(n.esquerda)
            pc_falso = self._emitir("JUMP_IF_FALSE", 0, linha=n.lineno)
            self._compilar_expr(n.direita)
            self._emitir("TO_BOOL", linha=n.lineno)
            pc_fim = self._emitir("JUMP", 0, linha=n.lineno)
            self._remendar_salto(pc_falso, self._pc_atual())
            idx_false = self._registrar_constante(False)
            self._emitir("LOAD", idx_false, linha=n.lineno)
            self._remendar_salto(pc_fim, self._pc_atual())
            return

        if op == "||":
            self._compilar_expr(n.esquerda)
            pc_verd = self._emitir("JUMP_IF_TRUE", 0, linha=n.lineno)
            self._compilar_expr(n.direita)
            self._emitir("TO_BOOL", linha=n.lineno)
            pc_fim = self._emitir("JUMP", 0, linha=n.lineno)
            self._remendar_salto(pc_verd, self._pc_atual())
            idx_true = self._registrar_constante(True)
            self._emitir("LOAD", idx_true, linha=n.lineno)
            self._remendar_salto(pc_fim, self._pc_atual())
            return

        self._compilar_expr(n.esquerda)
        self._compilar_expr(n.direita)
        if op in OPERADORES_COMPARACAO:
            self._emitir("COMPARE", op, linha=n.lineno)
        elif op in OPERADORES_BINARIOS:
            self._emitir("BINARY_OP", op, linha=n.lineno)
        else:
            raise self._erro_nao_suportado(f"operador '{op}'", n)


# ============================================================
# FUNCOES DE CONVENIENCIA
# ============================================================


def compilar_ast(
    ast: Node,
    fonte: Optional[str] = None,
    autoria: str = AUTORIA_PADRAO,
) -> ModuloGurub:
    """Compila uma AST GuruDev em um ModuloGurub."""
    return Compilador(fonte=fonte, autoria=autoria).compilar(ast)


_RE_INT_GRANDE = re.compile(rf"(?<![0-9.])[0-9]{{{MAX_DIGITOS_INT + 1},}}")


def _linha_int_grande(codigo: str) -> int:
    """Encontra a linha (base 1) do primeiro literal inteiro acima de 4300 digitos."""
    for num_linha, linha in enumerate(codigo.split("\n"), start=1):
        if _RE_INT_GRANDE.search(linha):
            return num_linha
    return 1


def _apagar_destino_obsoleto(origem: Path, destino: Path) -> None:
    """Remove somente o arquivo de destino se existir e nao for o proprio fonte."""
    try:
        if destino.is_file() or destino.is_symlink():
            if destino.resolve() != origem.resolve():
                destino.unlink()
    except OSError:
        pass


def compilar_codigo(
    codigo: str,
    fonte: Optional[str] = None,
    autoria: str = AUTORIA_PADRAO,
) -> ModuloGurub:
    """Faz parse e compila codigo-fonte GuruDev em ModuloGurub."""
    try:
        ast, erros = parse_com_erros(codigo, debug=False)
    except ValueError as exc:
        if "digits" in str(exc) or _RE_INT_GRANDE.search(codigo):
            linha = _linha_int_grande(codigo)
            raise ErroCompilacao(
                f"literal inteiro excede o limite de {MAX_DIGITOS_INT} dígitos "
                f"(linha {linha})"
            ) from None
        raise ErroCompilacao(f"valor literal inválido na compilação: {exc}") from None

    if erros or ast is None:
        if erros:
            primeiro = erros[0]
            linha = primeiro.get("linha")
            msg = primeiro.get("mensagem", "erro de sintaxe")
            sufixo = (
                f" (linha {linha})" if linha and f"linha {linha}" not in msg else ""
            )
            raise ErroCompilacao(f"{msg}{sufixo}")
        raise ErroCompilacao("falha no parsing: AST vazia (linha 0)")
    return compilar_ast(ast, fonte=fonte, autoria=autoria)


def compilar_arquivo(
    caminho_fonte: Union[str, Path],
    caminho_saida: Optional[Union[str, Path]] = None,
    autoria: str = AUTORIA_PADRAO,
) -> Tuple[Path, ModuloGurub]:
    """Compila um arquivo .guru e grava o .gurub atomicamente ao lado do fonte.

    Se a compilacao falhar, remove apenas o arquivo de destino obsoleto para
    evitar que um .gurub antigo pareca atualizado.
    """
    origem = Path(caminho_fonte)
    destino = (
        Path(caminho_saida)
        if caminho_saida is not None
        else caminho_gurub_padrao(origem)
    )
    try:
        codigo = origem.read_text(encoding="utf-8")
        modulo = compilar_codigo(codigo, fonte=str(origem), autoria=autoria)
        escrever_gurub(modulo, destino)
    except Exception:
        _apagar_destino_obsoleto(origem, destino)
        raise
    return destino, modulo
