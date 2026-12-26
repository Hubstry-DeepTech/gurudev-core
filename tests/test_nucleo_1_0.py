"""Nucleo 1.0: recursao profunda, linha dos erros, para-cada e JSON valido."""

import os
import subprocess
import sys

import pytest

from gurudev import GuruDevError, Interpreter, interpretar, parse
from gurudev import pilha
from gurudev.erros import SaidaPrograma

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DESCE = """
funcao desce(Int n) -> Int {
    se (n == 0) { retorna 0; }
    retorna 1 + desce(n - 1);
}
"""

# A recursao passa por dentro da biblioteca padrao (mapear), o caminho que
# mais ocupa a pilha nativa.
DESCE_MAPEAR = """
funcao desce(Int n) -> Int {
    se (n == 0) { retorna 0; }
    Array r = [n - 1].mapear(desce);
    retorna 1 + r[0];
}
"""


def _com_pilha(codigo, niveis):
    ast = parse(codigo)
    return pilha.executar_com_pilha(
        lambda: Interpreter(max_recursao=niveis).interpretar(ast), niveis
    )


# ---------------------------------------------------------------- recursao


def test_recursao_passa_de_98_niveis_no_uso_embutido():
    # Sem pilha propria e com o limite padrao do Python, 98 era o teto real,
    # abaixo do limite declarado (100). Agora o limite declarado e alcancado.
    interp = interpretar(DESCE + "Int r = desce(99);")
    assert interp.env.get("r") == 99
    with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
        interpretar(DESCE + "Int r = desce(100);")
    # e o hospedeiro pode pedir mais, dentro do limite do proprio Python
    interp = Interpreter(max_recursao=120).interpretar(
        parse(DESCE + "Int r = desce(115);")
    )
    assert interp.env.get("r") == 115


@pytest.mark.parametrize("codigo", [DESCE, DESCE_MAPEAR], ids=["simples", "mapear"])
def test_mil_niveis_com_pilha_propria(codigo):
    interp = _com_pilha(codigo + "Int r = desce(1000);", 1001)
    assert interp.env.get("r") == 1000


@pytest.mark.parametrize("codigo", [DESCE, DESCE_MAPEAR], ids=["simples", "mapear"])
def test_recursao_sem_fim_vira_erro_da_linguagem_com_pilha_propria(codigo):
    with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
        _com_pilha(codigo + "Int r = desce(-1);", 1000)


def test_expressao_muito_aninhada_por_nivel_tambem_termina_em_erro():
    # Cada nivel gasta mais quadros do que o reservado: o Python acusa o
    # limite antes de a pilha acabar, e o erro continua sendo da linguagem.
    aninhada = "1 + (" * 60 + "desce(n - 1)" + ")" * 60
    codigo = (
        "funcao desce(Int n) -> Int { se (n == 0) { retorna 0; } "
        f"retorna {aninhada}; }}"
    )
    with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
        _com_pilha(codigo + "Int r = desce(-1);", 1500)


def test_pilha_propria_restaura_o_limite_e_repassa_resultado_e_excecoes():
    antes = sys.getrecursionlimit()
    assert pilha.executar_com_pilha(lambda: 42, 500) == 42
    assert sys.getrecursionlimit() == antes

    def falha():
        raise GuruDevError("falhou")

    with pytest.raises(GuruDevError, match="falhou"):
        pilha.executar_com_pilha(falha, 10)

    def sai():
        raise SaidaPrograma(3)

    with pytest.raises(SaidaPrograma):
        pilha.executar_com_pilha(sai, 10)
    assert sys.getrecursionlimit() == antes


def test_contas_da_pilha():
    assert pilha.limite_de_quadros(1000) == 1000 + 1000 * pilha.QUADROS_POR_NIVEL
    tamanho = pilha.tamanho_da_pilha(1000)
    assert tamanho % pilha.PAGINA == 0
    assert tamanho >= pilha.limite_de_quadros(1000) * pilha.BYTES_POR_QUADRO - 4096
    assert pilha.tamanho_da_pilha(1) == pilha.PILHA_MINIMA
    assert pilha.tamanho_da_pilha(10**9) == pilha.PILHA_MAXIMA
    assert pilha.niveis_garantidos(tamanho) >= 999
    assert pilha.niveis_garantidos(0) == 0


def test_cli_roda_mil_niveis_e_limita_com_erro_claro(tmp_path):
    prog = tmp_path / "rec.guru"
    prog.write_text(
        DESCE + "escrever(desce(900));\nescrever(desce(5000));\n", encoding="utf-8"
    )
    ambiente = {**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"}
    base = [sys.executable, "-m", "gurudev.cli", "run"]
    r = subprocess.run(
        base + [str(prog)], capture_output=True, text=True, timeout=120, env=ambiente
    )
    assert r.returncode == 1
    assert r.stdout.startswith("900\n")
    assert "profundidade maxima de recursao excedida" in r.stdout
    assert "Traceback" not in r.stdout + r.stderr

    r = subprocess.run(
        base + ["--max-recursao=6000", str(prog)],
        capture_output=True,
        text=True,
        timeout=120,
        env=ambiente,
    )
    if pilha.cabe_na_pilha(6000):
        assert (r.returncode, r.stdout, r.stderr) == (0, "900\n5000\n", "")
    else:  # Windows com Python 3.10: reduz o limite, avisa e nao derruba o processo
        assert r.returncode == 1 and r.stdout.startswith("900\n")
        assert "a pilha nao comporta 6000 chamadas" in r.stderr


def test_limite_maior_que_a_pilha_e_reduzido_com_aviso(monkeypatch, capsys):
    from gurudev import cli

    monkeypatch.setattr(pilha, "NO_WINDOWS", True)
    monkeypatch.setattr(pilha, "PILHA_MAXIMA", 255 * 1024 * 1024)
    monkeypatch.setattr(pilha, "BYTES_POR_QUADRO", 4096)
    assert cli._com_pilha(lambda niveis: niveis, 6000) == 1607
    assert "6000 chamadas" in capsys.readouterr().err
    assert cli._com_pilha(lambda niveis: niveis, 1000) == 1000
    assert capsys.readouterr().err == ""


# ---------------------------------------------------------------- linha


@pytest.mark.parametrize(
    "codigo, linha",
    [
        ("Int a = 1;\nInt b = nao_existe;\n", 2),
        ('Int a = 1;\n\n\na = "texto";\n', 4),
        ('Int a = 1;\nACU.a = "texto";\n', 2),
        ('funcao f(Int n) -> Int {\n  retorna n;\n}\n\nf("x");\n', 5),
        ('funcao f() -> Int {\n  retorna "x";\n}\nInt r = f();\n', 4),
        ("Array a = [1];\nse (verdadeiro) {\n  escrever(a[3]);\n}\n", 3),
        ('classe C { Int x = 0; }\nC c = C();\nc.x = "a";\n', 3),
        ("Object o = {};\nescrever(o.chaves().primeiro());\n", 2),
        ("Int i = 0;\nenquanto (i < 3) {\n  i = i + 1;\n  i = i / 0;\n}\n", 4),
        ("nao_definida();\n", 1),
    ],
)
def test_erro_de_execucao_traz_a_linha(codigo, linha):
    with pytest.raises(GuruDevError) as erro:
        interpretar(codigo)
    assert erro.value.linha == linha
    assert erro.value.arquivo is None
    assert erro.value.onde() == f"linha {linha}"
    # a mensagem em si nao muda: quem a compara continua funcionando
    assert f"linha {linha}:" in erro.value.localizado()


def test_erro_sem_localizacao_conhecida():
    erro = GuruDevError("algo")
    assert erro.onde() == "" and erro.localizado() == "algo"
    with pytest.raises(GuruDevError, match="AST vazia"):
        Interpreter().interpretar(None)


def test_declaracoes_e_parametros_guardam_a_linha():
    ast = parse("\n\nInt x = 1;\nfuncao f(Int a,\n  Int b) { }\nNOM.Int y = 2;\n")
    declaracao, funcao, com_caso = ast.elementos
    assert declaracao.lineno == 3
    assert [p.lineno for p in funcao.parametros] == [4, 5]
    assert com_caso.lineno == 6


# ---------------------------------------------------------------- para-cada


def test_para_cada_percorre_expressao(capsys):
    interpretar("""
Object o = {"b": 2, "a": 1};
para (String chave : o.chaves()) { escrever(chave); }
para (String parte : "x,y".dividir(",")) { escrever(parte); }
para (Int n : [1, 2] + [3]) { escrever(n); }
para (Array par : o.itens()) { escrever(par[0], par[1]); }
para (String letra : "ab") { escrever(letra); }
para (String chave : o) { escrever(chave); }
""")
    assert capsys.readouterr().out.split() == ("b a x y 1 2 3 b 2 a 1 a b b a".split())


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("Int x = 5; para (Int i : x) { }", "para: Int nao pode ser percorrido"),
        ("para (Int i : 2 + 3) { }", "para: Int nao pode ser percorrido"),
        ("para (Int i : nulo) { }", "para: Void nao pode ser percorrido"),
        ("classe A {} A a = A(); para (Int i : a) { }", "para: A nao pode"),
        ("classe A {} para (Int i : A) { }", "nao pode ser percorrido"),
        ("para (Int i : inexistente) { }", "variavel 'inexistente' nao definida"),
        (
            'Object o = {"a": 1}; para (String k : o) { o["b" + k] = 1; }',
            "mudou de tamanho durante o percurso",
        ),
    ],
)
def test_para_cada_sobre_valor_que_nao_e_colecao(codigo, mensagem):
    with pytest.raises(GuruDevError, match=mensagem):
        interpretar(codigo)


# ---------------------------------------------------------------- JSON


def test_para_json_recusa_infinito_e_indefinido():
    for expressao in ("potencia(10.0, 308) * 10.0", "[1, potencia(10.0, 308) * -10.0]"):
        with pytest.raises(GuruDevError, match="nao tem representacao em JSON"):
            interpretar(f"escrever(para_json({expressao}));")


@pytest.mark.parametrize("texto", ["NaN", "[Infinity]", '{\\"a\\": -Infinity}'])
def test_de_json_recusa_o_que_nao_e_json(texto):
    with pytest.raises(GuruDevError, match="nao e JSON valido"):
        interpretar(f'escrever(de_json("{texto}"));')


def test_json_valido_continua_igual(capsys):
    interpretar(
        'escrever(para_json(de_json("[1, 2.5, null, true]")).substituir("\\n", ""));'
    )
    assert capsys.readouterr().out == "[  1,  2.5,  null,  true]\n"
