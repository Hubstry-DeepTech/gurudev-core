"""
Testes diferenciais da Etapa E — Interpretador (gabarito) vs Compilador + .gurub + GVM.

Compara saida padrao, erro (status e mensagem) e codigo de saida em:
  1. Todos os arquivos de examples/*.guru
  2. Todo o corpus de tests/fuzz_regressoes/casos/ e conformidade/
  3. Corpus curado de contratos de linguagem (tests/)
  4. 120 programas gerados deterministicamente com semente fixa (SEED = 20261226)

Nenhuma divergencia e mascarada como 'nao suportado': apenas rejeicoes explicitas
em tempo de compilacao por construtos fora do escopo (classe, compensacao, importar,
paralelo, subescrita, em) ou por coordenada GuruMatrix fora dos eixos sao contadas
separadamente.
"""

from __future__ import annotations

import contextlib
import io
import random
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple
from unittest.mock import patch

import pytest

from gurudev.compilador import ErroCompilacao, compilar_ast, serializar_gurub
from gurudev.erros import GuruDevError
from gurudev.gurumatrix import ErroGuruMatrix
from gurudev.gvm import GVM, carregar_gurub_texto
from gurudev.interpreter import Interpreter
from gurudev.parser import parse_com_erros

RAIZ_REPO = Path(__file__).resolve().parents[2]
SEMENTE_FIXA = 20261226


@dataclass(frozen=True)
class ResultadoExec:
    # ok | erro | erro_py | parse_erro | nao_suportado | erro_matriz
    status: str
    stdout: str
    erro: Optional[str]
    codigo_saida: int


def executar_interpretador(ast) -> ResultadoExec:
    buf = io.StringIO()
    with patch("sys.stdin", io.StringIO("")), contextlib.redirect_stdout(buf):
        try:
            Interpreter().interpretar(ast)
            return ResultadoExec("ok", buf.getvalue(), None, 0)
        except GuruDevError as exc:
            return ResultadoExec("erro", buf.getvalue(), str(exc), 1)
        except Exception as exc:  # pragma: no cover - diagnostico defensivo
            return ResultadoExec(
                "erro_py", buf.getvalue(), f"{type(exc).__name__}: {exc}", 1
            )


def executar_gvm_completa(ast) -> ResultadoExec:
    try:
        modulo = compilar_ast(ast)
    except ErroCompilacao as exc:
        msg = str(exc)
        if "não suportado" in msg:
            return ResultadoExec("nao_suportado", "", msg, 1)
        return ResultadoExec("erro", "", msg, 1)
    except ErroGuruMatrix as exc:
        return ResultadoExec("erro_matriz", "", str(exc), 1)

    texto_gurub = serializar_gurub(modulo)
    modulo_carregado = carregar_gurub_texto(texto_gurub)

    buf = io.StringIO()
    with patch("sys.stdin", io.StringIO("")), contextlib.redirect_stdout(buf):
        try:
            res = GVM(max_instrucoes=200_000).executar(modulo_carregado)
            return ResultadoExec("ok", buf.getvalue(), None, res.codigo_saida)
        except GuruDevError as exc:
            return ResultadoExec("erro", buf.getvalue(), str(exc), 1)
        except Exception as exc:  # pragma: no cover - diagnostico defensivo
            return ResultadoExec(
                "erro_py", buf.getvalue(), f"{type(exc).__name__}: {exc}", 1
            )


def comparar_codigo(codigo: str) -> Tuple[str, ResultadoExec, ResultadoExec]:
    """Compara Interpretador vs GVM para um programa GuruDev.

    Retorna (classificacao, res_interp, res_gvm), onde classificacao e:
      'parse_erro' | 'nao_suportado' | 'erro_matriz' | 'igual' | 'divergente'
    """
    with contextlib.redirect_stdout(io.StringIO()):
        ast, errs = parse_com_erros(codigo, debug=False)
    if errs or ast is None:
        vazio = ResultadoExec("parse_erro", "", "erro de parse", 1)
        return "parse_erro", vazio, vazio

    ri = executar_interpretador(ast)
    rg = executar_gvm_completa(ast)

    if rg.status == "nao_suportado":
        return "nao_suportado", ri, rg
    if rg.status == "erro_matriz":
        return "erro_matriz", ri, rg

    mesmo_status = ri.status == rg.status
    mesma_saida = ri.stdout == rg.stdout
    mesmo_codigo = ri.codigo_saida == rg.codigo_saida
    mesmo_erro = ri.erro == rg.erro

    if mesmo_status and mesma_saida and mesmo_codigo and mesmo_erro:
        return "igual", ri, rg
    return "divergente", ri, rg


# ============================================================
# GERADOR DETERMINISTICO (SEMENTE FIXA)
# ============================================================


def gerar_programas_semente_fixa(
    semente: int = SEMENTE_FIXA, quantidade: int = 120
) -> List[Tuple[str, str]]:
    """Gera programas GuruDev deterministicos cobrindo todas as construcoes da GVM."""
    rng = random.Random(semente)
    programas: List[Tuple[str, str]] = []

    def _expr_int(prof: int = 0) -> str:
        if prof >= 2 or rng.random() < 0.45:
            return str(rng.randint(-15, 25))
        op = rng.choice(["+", "-", "*", "%"])
        esq = _expr_int(prof + 1)
        dir_ = _expr_int(prof + 1)
        if op == "%":
            dir_ = str(rng.choice([1, 2, 3, 5, 7]))
        return f"({esq} {op} {dir_})"

    for idx in range(quantidade):
        cat = idx % 8
        if cat == 0:
            # Aritmetica, comparacoes, unarios e curto-circuito
            a = _expr_int()
            b = _expr_int()
            c = rng.randint(1, 9)
            code = (
                f"Int a = {a};\n"
                f"Int b = {b};\n"
                f"Bool p = (a > b) && ((a + b) % {c} >= 0);\n"
                f"Bool q = (a == b) || (!p);\n"
                f"escrever(a, b, -a, p, q, a != b, a <= b, a >= b);\n"
            )
        elif cat == 1:
            # Fluxo se / senao_se / senao + escopo de bloco
            x = rng.randint(-10, 30)
            lim1 = rng.randint(0, 10)
            lim2 = lim1 + rng.randint(1, 10)
            code = (
                f"Int x = {x};\n"
                f"Int r = 0;\n"
                f"se (x < {lim1}) {{\n"
                f"    Int y = x * 2;\n"
                f"    r = y + 1;\n"
                f"}} senao_se (x <= {lim2}) {{\n"
                f"    constante Int y = x + 3;\n"
                f"    r = y;\n"
                f"}} senao {{\n"
                f"    r = x - 5;\n"
                f"}}\n"
                f"escrever(x, r);\n"
            )
        elif cat == 2:
            # Lacos enquanto + para + break/continue
            n = rng.randint(3, 12)
            pular = rng.randint(1, n - 1)
            parar = rng.randint(pular, n)
            code = (
                f"Int s = 0;\n"
                f"para (Int i = 0; i < {n}; i = i + 1) {{\n"
                f"    se (i == {pular}) {{ continua; }}\n"
                f"    se (i == {parar}) {{ quebra; }}\n"
                f"    s = s + i;\n"
                f"}}\n"
                f"Int w = {n};\n"
                f"enquanto (w > 0) {{\n"
                f"    w = w - 2;\n"
                f"    s = s + w;\n"
                f"}}\n"
                f"escrever(s, w);\n"
            )
        elif cat == 3:
            # Funcoes, recursao, escopo lexico e parametros opcionais
            base = rng.randint(1, 7)
            k = rng.randint(1, 6)
            code = (
                f"Int g = {base};\n"
                f"funcao acum(Int n, Int passo = g) -> Int {{\n"
                f"    se (n <= 0) {{ return 0; }}\n"
                f"    return passo + acum(n - 1, passo);\n"
                f"}}\n"
                f"funcao teste() {{\n"
                f"    Int g = 999;\n"
                f"    escrever(acum({k}), acum({k}, 2), g);\n"
                f"}}\n"
                f"teste();\n"
            )
        elif cat == 4:
            # Fechamentos, funcoes como valor, mapear e filtrar
            vals = [rng.randint(-5, 10) for _ in range(rng.randint(2, 6))]
            fator = rng.randint(2, 5)
            limiar = rng.randint(-2, 4)
            code = (
                f"funcao criar_mul(Int f) {{\n"
                f"    funcao m(Int x) -> Int {{ return x * f; }}\n"
                f"    return m;\n"
                f"}}\n"
                f"funcao maior(Int x) -> Bool {{ return x > {limiar}; }}\n"
                f"Array xs = {vals};\n"
                f"Funcao mul = criar_mul({fator});\n"
                f"escrever(xs.filtrar(maior).mapear(mul));\n"
            )
        elif cat == 5:
            # Listas, objetos, indices, para-cada e metodos nativos
            nums = [rng.randint(1, 20) for _ in range(4)]
            palavra = rng.choice(["GuruDev", "  matriz  ", "AlphaBeta", "codigo"])
            code = (
                f"Array xs = {nums};\n"
                f"xs.adicionar({rng.randint(1, 9)});\n"
                f"xs[0] = xs[0] + 1;\n"
                f"Int soma = 0;\n"
                f"para (Int v : xs) {{ soma = soma + v; }}\n"
                f'Object obj = {{"soma": soma, "tam": xs.tamanho()}};\n'
                f'obj["dobro"] = obj.soma * 2;\n'
                f'String s = "{palavra}";\n'
                'escrever(obj.chaves(), obj.obter("dobro"), '
                "s.trim().maiusculo(), xs.ordenar());\n"
            )
        elif cat == 6:
            # Blocos com coordenadas GuruMatrix validas (matriz nunca muda resultado)
            ont = rng.choice(["substancia", "quantidade", "relacao", "acao"])
            campo = rng.choice(["arte", "ciencia", "filosofia", "espiritual", "geral"])
            nivel = rng.choice(["literal", "alegorico", "ontologico", "holistico"])
            v1 = rng.randint(1, 20)
            v2 = rng.randint(1, 20)
            code = (
                "[bloco]\n"
                "  [sobrescrita]\n"
                f'    [ont="{ont}"]\n'
                f'    [clave="{campo}"]\n'
                f'    [nivel="{nivel}"]\n'
                "  [/sobrescrita]\n"
                "  ¡codigo!\n"
                f"    Int a = {v1};\n"
                f"    Int b = {v2};\n"
                "    escrever(a + b, maximo(a, b), minimo(a, b));\n"
                "  !/codigo!\n"
                "[/bloco]\n"
            )
        else:
            # Casos de erro deterministicos (divisao por zero, tipo, indice, constante)
            tipo_erro = rng.choice(["div0", "tipo", "indice", "constante", "chave"])
            if tipo_erro == "div0":
                code = f"escrever({rng.randint(1, 9)}); Int x = 10 / 0;"
            elif tipo_erro == "tipo":
                code = 'Int x = "nao_numero";'
            elif tipo_erro == "indice":
                code = f"Array a = [1, 2]; escrever(a[{rng.randint(3, 9)}]);"
            elif tipo_erro == "constante":
                code = "constante Array a = [1]; a.adicionar(2);"
            else:
                code = 'Object o = {"a": 1}; escrever(o["inexistente"]);'
        programas.append((f"gen_{idx:03d}_cat{cat}", code))

    return programas


CORPUS_CONTRATOS_TESTS: List[Tuple[str, str]] = [
    (
        "curto_circuito_div0",
        "escrever(falso && (1 / 0 == 0), verdadeiro || (1 / 0 == 0));",
    ),
    (
        "igualdade_estrita_bool_int",
        "escrever(verdadeiro == 1, falso == 0, "
        "[verdadeiro].contem(1), [1].contem(verdadeiro));",
    ),
    (
        "escopo_lexico_recursao_mutua",
        """
        funcao par(Int n) -> Int { se (n == 0) { return 1; } return impar(n - 1); }
        funcao impar(Int n) -> Int { se (n == 0) { return 0; } return par(n - 1); }
        escrever(par(10), par(7));
        """,
    ),
    (
        "variavel_nao_esconde_funcao_na_chamada",
        "funcao dobro(Int x) -> Int { return x * 2; } "
        "Int dobro = 3; escrever(dobro, dobro(9));",
    ),
    (
        "funcao_altera_lista_em_mapear",
        """
        Array a = [1, 2];
        funcao cresce(Int x) { a.adicionar(x); return x; }
        escrever(a.mapear(cresce), a);
        """,
    ),
    (
        "constante_caminho_objeto_e_array",
        'constante Object o = {"a": [1, 2]}; o["a"].adicionar(3);',
    ),
    (
        "acu_cria_e_atualiza",
        "ACU.x = 10; ACU.x = x + 5; escrever(x);",
    ),
    (
        "abl_copia_profunda",
        "Array a = [1, 2]; ABL.Array b = a; b.adicionar(3); escrever(a, b);",
    ),
    (
        "objeto_metodos_e_funcao_guardada",
        """
        funcao somar(Int a, Int b) -> Int { return a + b; }
        Object o = {"chaves": somar, "x": 1};
        escrever(o.chaves(2, 3), o.tem_chave("x"), o.obter("y", 42), o.tamanho());
        """,
    ),
    (
        "nativas_matematicas_e_json",
        """
        escrever(teto(2.1), piso(2.9), absoluto(-7), raiz(81), potencia(2, 5));
        Object p = de_json(para_json({"a": [1, verdadeiro, nulo]}));
        escrever(p["a"]);
        """,
    ),
    (
        "fronteira_python_bloqueada",
        'String s = "abc"; escrever(s.__class__);',
    ),
    (
        "break_em_funcao_chamada_por_mapear",
        "funcao q(Int x) { quebra; } escrever([1].mapear(q));",
    ),
]


class TestDiferencial:
    def test_exemplos_repositorio(self):
        arquivos = sorted((RAIZ_REPO / "examples").glob("*.guru"))
        assert len(arquivos) > 0

        iguais = 0
        divergentes = []
        nao_suportados = []
        erros_matriz = []

        for arq in arquivos:
            cls, ri, rg = comparar_codigo(arq.read_text(encoding="utf-8"))
            if cls == "igual":
                iguais += 1
            elif cls == "nao_suportado":
                nao_suportados.append((arq.name, rg.erro))
            elif cls == "erro_matriz":
                erros_matriz.append((arq.name, rg.erro))
            elif cls == "divergente":
                divergentes.append((arq.name, ri, rg))

        assert iguais >= 3
        assert divergentes == [], f"Divergencias em examples/: {divergentes}"

    def test_corpus_fuzz_regressoes_casos(self):
        arquivos = sorted(
            (RAIZ_REPO / "tests" / "fuzz_regressoes" / "casos").glob("*.guru")
        )
        assert len(arquivos) > 0

        iguais = 0
        divergentes = []
        nao_suportados = []

        for arq in arquivos:
            cls, ri, rg = comparar_codigo(arq.read_text(encoding="utf-8"))
            if cls == "igual":
                iguais += 1
            elif cls == "nao_suportado":
                nao_suportados.append((arq.name, rg.erro))
            elif cls == "divergente":
                divergentes.append((arq.name, ri, rg))

        assert iguais >= 50
        assert divergentes == [], f"Divergencias em casos/: {divergentes}"

    def test_corpus_fuzz_regressoes_conformidade(self):
        arquivos = sorted(
            (RAIZ_REPO / "tests" / "fuzz_regressoes" / "conformidade").glob("*.guru")
        )
        assert len(arquivos) > 0

        iguais = 0
        divergentes = []

        for arq in arquivos:
            cls, ri, rg = comparar_codigo(arq.read_text(encoding="utf-8"))
            if cls == "igual":
                iguais += 1
            elif cls == "divergente":
                divergentes.append((arq.name, ri, rg))

        assert iguais >= 25
        assert divergentes == [], f"Divergencias em conformidade/: {divergentes}"

    @pytest.mark.parametrize(
        "nome, codigo",
        CORPUS_CONTRATOS_TESTS,
        ids=[nome for nome, _ in CORPUS_CONTRATOS_TESTS],
    )
    def test_corpus_contratos_linguagem(self, nome, codigo):
        cls, ri, rg = comparar_codigo(codigo)
        assert cls == "igual", f"{nome}: interp={ri} vs gvm={rg}"

    def test_programas_gerados_semente_fixa(self):
        programas = gerar_programas_semente_fixa(SEMENTE_FIXA, quantidade=120)
        assert len(programas) == 120

        iguais = 0
        divergentes = []
        nao_suportados = []

        for nome, codigo in programas:
            cls, ri, rg = comparar_codigo(codigo)
            if cls == "igual":
                iguais += 1
            elif cls == "nao_suportado":
                nao_suportados.append((nome, rg.erro))
            else:
                divergentes.append((nome, cls, ri, rg))

        assert nao_suportados == []
        assert divergentes == [], f"Divergencias em gerados: {divergentes[:5]}"
        assert iguais == 120
