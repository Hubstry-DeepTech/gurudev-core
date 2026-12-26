"""Compilador, IR, arquivo .gurub e maquina virtual (GVM v0.1)."""

import contextlib
import hashlib
import io
import os
import pickle
import random
import subprocess
import sys

import pytest

from gurudev import GVM, GuruDevError, Permissoes, compilar_fonte
from gurudev import ir, pilha
from gurudev.compilador import ErroDeCompilacao
from gurudev.gurub import ErroDeGurub, carregar, desserializar, gravar, serializar
from gurudev.gurumatrix import ErroDeEixo
from gurudev.gvm import executar_arquivo
from gurudev.interpreter import Interpreter
from gurudev.parser import parse

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", *args],
        cwd=cwd or RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
    )


def _na_gvm(fonte, **opcoes):
    """Caminho completo: compilar, gravar em bytes, carregar e executar."""
    programa = desserializar(serializar(compilar_fonte(fonte, "p.guru")))
    return GVM(**opcoes).executar(programa)


def _saida(funcao):
    """(saida, erro, linha, codigo de saida) de uma execucao."""
    texto = io.StringIO()
    try:
        with contextlib.redirect_stdout(texto):
            maquina = funcao()
    except GuruDevError as erro:
        return texto.getvalue(), str(erro), erro.linha, None
    return texto.getvalue(), None, None, maquina.codigo_saida


def _nos_dois(fonte, **opcoes):
    """Resultado na GVM, conferido contra o interpretador (o gabarito)."""

    def interpretador():
        interp = Interpreter(**opcoes)
        interp.definir_arquivo_principal("p.guru")
        return interp.interpretar(parse(fonte))

    gabarito = _saida(interpretador)
    obtido = _saida(lambda: _na_gvm(fonte, **opcoes))
    assert obtido == gabarito
    return obtido


BLOCO = (
    "[bloco]\n[sobrescrita]\n{atributos}\n[/sobrescrita]\n"
    "¡codigo!\n{codigo}\n!/codigo!\n[/bloco]\n"
)


# ---------------------------------------------------------------- construcoes


@pytest.mark.parametrize(
    "fonte, esperado",
    [
        ('escrever("ola");', "ola\n"),
        ("escrever(1 + 2 * 3); escrever(7 / 2); escrever(7 % 3);", "7\n3.5\n1\n"),
        ('escrever("a" + 1 + verdadeiro + nulo);', "a1verdadeironulo\n"),
        (
            "escrever(1 < 2 && 2 >= 2 || falso); escrever(!verdadeiro);",
            "verdadeiro\nfalso\n",
        ),
        (
            "escrever(-(3 - 5)); escrever(1 == 1.0); escrever(1 != 2);",
            "2\nverdadeiro\nverdadeiro\n",
        ),
        ("Int x = 1; x = x + 1; escrever(x);", "2\n"),
        ("constante Int c = 5; escrever(c * 2);", "10\n"),
        (
            'Int x = 3; se (x > 2) { escrever("maior"); } senao { escrever("menor"); }',
            "maior\n",
        ),
        (
            'Int x = 2; se (x == 1) { escrever("um"); } senao_se (x == 2) '
            '{ escrever("dois"); } senao { escrever("outro"); }',
            "dois\n",
        ),
        ("Int i = 0; enquanto (i < 3) { escrever(i); i = i + 1; }", "0\n1\n2\n"),
        ("para (Int i = 0; i < 3; i = i + 1) { escrever(i); }", "0\n1\n2\n"),
        ("para (Int v : [4, 5]) { escrever(v); }", "4\n5\n"),
        ('para (String c : "ab") { escrever(c); }', "a\nb\n"),
        ('para (String k : {"a": 1, "b": 2}) { escrever(k); }', "a\nb\n"),
        (
            "para (Int i = 0; i < 9; i = i + 1) { se (i == 1) { continue; } "
            "se (i == 3) { break; } escrever(i); }",
            "0\n2\n",
        ),
        (
            "para (Int v : [1, 2, 3, 4]) { se (v == 2) { continue; } "
            "se (v == 4) { break; } escrever(v); }",
            "1\n3\n",
        ),
        (
            "Int i = 0; enquanto (verdadeiro) { i = i + 1; se (i < 3) { continue; } "
            "break; } escrever(i);",
            "3\n",
        ),
        (
            "funcao soma(Int a, Int b) -> Int { retorna a + b; } escrever(soma(2, 3));",
            "5\n",
        ),
        (
            "funcao f(Int a, Int b = 10) { retorna a "
            "+ b; } escrever(f(1)); escrever(f(1, 2));",
            "11\n3\n",
        ),
        ("funcao f() { } escrever(f());", "nulo\n"),
        (
            "funcao fat(Int n) -> Int { se (n <= 1) { retorna 1; } "
            "retorna n * fat(n - 1); } escrever(fat(10));",
            "3628800\n",
        ),
        (
            "funcao fora() { Int n = 0; funcao inc() { n = n + 1; retorna n; } "
            "retorna inc; } Funcao c = fora(); c(); escrever(c());",
            "2\n",
        ),
        (
            "funcao dobro(Int x) { retorna x * 2; } escrever([1, 2].mapear(dobro));",
            "[2, 4]\n",
        ),
        (
            "funcao par(Int x) { retorna x % 2 == "
            "0; } escrever([1, 2, 4].filtrar(par));",
            "[2, 4]\n",
        ),
        ("Funcao f = tamanho; escrever(f([1, 2]));", "2\n"),
        (
            "Array a = [1, [2, 3]]; a[1][0] = 9; "
            "a.adicionar(4); escrever(a); escrever(a[1][1]);",
            "[1, [9, 3], 4]\n3\n",
        ),
        (
            "Array a = [3, 1, 2]; a.ordenar(); "
            'escrever(a.juntar("-")); escrever(a.tamanho());',
            "1-2-3\n3\n",
        ),
        (
            'Object o = {"a": 1}; o.b = [2]; o["c"] = '
            '3; escrever(o); escrever(o.a + o["c"]);',
            "{'a': 1, 'b': [2], 'c': 3}\n4\n",
        ),
        (
            'Object o = {"a": 1}; escrever(o.chaves()); '
            'escrever(o.tem_chave("a")); escrever(o.x);',
            "['a']\nverdadeiro\nnulo\n",
        ),
        (
            'escrever("a,b".dividir(",")); '
            'escrever("abc".maiusculo()); escrever("abc"[1]);',
            "['a', 'b']\nABC\nb\n",
        ),
        (
            'escrever(tamanho("abc")); escrever(tipo_de(1.5)); '
            'escrever(de_json("[1, 2]"));',
            "3\nFloat\n[1, 2]\n",
        ),
        ("serie { Int x = 1; escrever(x); } escrever(x);", "1\n1\n"),
        (
            "Int x = 1; se (verdadeiro) { Int x = 2; escrever(x); } escrever(x);",
            "2\n1\n",
        ),
    ],
)
def test_construcao_suportada_da_o_mesmo_resultado(fonte, esperado):
    saida, erro, _, codigo = _nos_dois(fonte)
    assert (saida, erro, codigo) == (esperado, None, None)


@pytest.mark.parametrize(
    "fonte, saida, mensagem, linha",
    [
        ("escrever(1);\nescrever(1 / 0);", "1\n", "divisao por zero (linha 2)", 2),
        ("escrever(naoexiste);", "", "variavel 'naoexiste' nao definida", 1),
        ("\nnaoexiste(1);", "", "funcao 'naoexiste' indefinida", 2),
        (
            'Int x = "a";',
            "",
            "tipo incompativel: variavel 'x' e Int, recebeu String",
            1,
        ),
        (
            'Int x = 1;\nx = "a";',
            "",
            "tipo incompativel: variavel 'x' e Int, recebeu String",
            2,
        ),
        ("constante Int c = 1;\nc = 2;", "", "'c' e constante e nao pode mudar", 2),
        (
            "constante Array a = [1];\n\na.adicionar(2);",
            "",
            "'a' e constante e nao pode mudar (linha 3)",
            3,
        ),
        (
            "Array a = [1];\nescrever(a[3]);",
            "",
            "indice 3 fora dos limites: Array de tamanho 1 (linha 2)",
            2,
        ),
        (
            'Array a = [1];\na["x"] = 1;',
            "",
            "indice de Array deve ser Int, recebeu String (linha 2)",
            2,
        ),
        (
            'String s = "a";\ns[0] = "b";',
            "",
            "String nao pode ser alterada por indice (linha 2)",
            2,
        ),
        (
            'Object o = {"a": 1};\nescrever(o["b"]);',
            "",
            "chave 'b' nao existe no objeto (linha 2)",
            2,
        ),
        (
            "Object o = {1: 2};",
            "",
            "chave de objeto deve ser String, recebeu Int (linha 1)",
            1,
        ),
        (
            'escrever(1 < "a");',
            "",
            "operador '<' nao suportado para Int e String (linha 1)",
            1,
        ),
        ('escrever(-"a");', "", "operador '-' nao suportado para String (linha 1)", 1),
        (
            'escrever("abc".naoexiste());',
            "",
            "metodo 'naoexiste' nao encontrado em String",
            1,
        ),
        ("Int n = 1;\nn.x = 2;", "", "nao e possivel atribuir 'x' em 'n'", 2),
        (
            "Array a = [1];\nescrever(a._x);",
            "",
            "acesso a '_x' nao permitido: nomes iniciados por '_' sao internos",
            2,
        ),
        (
            "para (Int x : 5) { }",
            "",
            "para: Int nao pode ser percorrido; use Array, String ou Object (linha 1)",
            1,
        ),
        (
            "funcao f(Int a) { }\nf();",
            "",
            "funcao 'f' espera 1 argumento(s), recebeu 0",
            2,
        ),
        (
            'funcao f(Int a) { }\nf("s");',
            "",
            "tipo incompativel: parametro 'a' de 'f' e Int, recebeu String",
            2,
        ),
        (
            'funcao f() -> Int { retorna "s"; }\n\nf();',
            "",
            "tipo incompativel: retorno de 'f' e Int, recebeu String",
            3,
        ),
        (
            "funcao f() { retorna f(); }\nf();",
            "",
            "profundidade maxima de recursao excedida",
            1,
        ),
        ("escrever(1);\nbreak;", "1\n", "break fora de laco", 2),
        ("continue;", "", "continue fora de laco", 1),
        ("escrever(1);\nretorna 2;", "1\n", "return fora de funcao", 2),
        ("funcao f() { break; }\n\nf();", "", "break fora de laco", 1),
        ("Foo x = 1;", "", "tipo 'Foo' nao existe: variavel 'x'", 1),
        ("Imagem i = 1;", "", "tipo multimodal 'Imagem' ainda nao implementado", 1),
        (
            'ler_arquivo("x.txt");',
            "",
            "ler_arquivo(): acesso a arquivos nao permitido. Quem "
            "executa o programa precisa conceder permissao de leitura",
            1,
        ),
    ],
)
def test_erro_igual_ao_do_interpretador_com_a_mesma_linha(
    fonte, saida, mensagem, linha
):
    obtido = _nos_dois(fonte)
    assert obtido == (saida, mensagem, linha, None)


def test_ordem_de_avaliacao_igual_a_do_interpretador():
    fonte = (
        "funcao lado(String s) { escrever(s); retorna [1, 2, 3]; }\n"
        'lado("alvo")[lado("indice")[0]] = lado("valor")[0];\n'
        'Object o = {"k": lado("v1"), "j": lado("v2")};\n'
        'escrever(lado("a")[0] + lado("b")[1] * lado("c")[2]);\n'
    )
    saida, erro, _, _ = _nos_dois(fonte)
    assert erro is None
    assert saida == "alvo\nindice\nvalor\nv1\nv2\na\nb\nc\n7\n"


def test_sair_args_e_permissoes():
    saida, erro, _, codigo = _nos_dois(
        'escrever(args().juntar("|")); sair(7); escrever("nao");',
        argumentos=["a", "-b"],
    )
    assert (saida, erro, codigo) == ("a|-b\n", None, 7)
    _, erro, _, _ = _nos_dois("sair(256);")
    assert "entre 0 e 255" in erro
    _, erro, _, _ = _nos_dois("sair(verdadeiro);")
    assert "espera Int" in erro


def test_arquivos_com_permissao(tmp_path):
    caminho = str(tmp_path / "x.txt").replace("\\", "/")
    fonte = (
        f'escrever_arquivo("{caminho}", "a"); anexar_arquivo("{caminho}", "b");'
        f'escrever(ler_arquivo("{caminho}")); escrever(arquivo_existe("{caminho}"));'
    )
    saida, erro, _, _ = _saida(lambda: _na_gvm(fonte, permissoes=Permissoes.todas()))
    assert (saida, erro) == ("ab\nverdadeiro\n", None)
    _, erro, _, _ = _saida(lambda: _na_gvm(fonte))  # embutido, sem permissao
    assert "acesso a arquivos nao permitido" in erro


def test_recursao_nao_usa_a_pilha_do_python():
    fonte = (
        "funcao desce(Int n) -> Int { se (n == 0) { retorna 0; } "
        "retorna 1 + desce(n - 1); }\nescrever(desce(20000));"
    )
    limite = sys.getrecursionlimit()
    saida, erro, _, _ = _saida(lambda: _na_gvm(fonte, max_recursao=30000))
    assert (saida, erro) == ("20000\n", None)
    assert sys.getrecursionlimit() == limite
    saida, erro, linha, _ = _saida(lambda: _na_gvm(fonte))  # padrao: 100 niveis
    assert (saida, erro, linha) == ("", "profundidade maxima de recursao excedida", 1)


def test_limite_de_passos_interrompe_laco_sem_fim():
    saida, erro, linha, _ = _saida(
        lambda: _na_gvm(
            "Int i = 0;\n" + "enquanto (verdadeiro) { i = i + 1; }", max_passos=500
        )
    )
    assert erro == "limite de 500 passos da maquina virtual excedido"
    assert linha == 2
    saida, erro, _, _ = _saida(
        lambda: _na_gvm(
            "para (Int i = 0; i < 9; i = i + 1) { }\nescrever(1);", max_passos=500
        )
    )
    assert (saida, erro) == ("1\n", None)


def test_casos_gramaticais_na_gvm():
    fonte = (
        'funcao ola() -> String { retorna "oi"; }\n'
        "VOC funcao chamada() { retorna 1; }\n"
        "VOC.ola();\n"
        "DAT.resultado = 42;\n"
        "ACU.x = 10; ACU.x = 20;\n"
        "Int fora = 1;\n"
        "funcao isolada() { retorna 5; }\n"
        "escrever(INS.isolada());\n"
        "Array original = [1, 2];\n"
        "ABL.copia = original;\n"
        "copia.adicionar(3);\n"
        "escrever(original); escrever(copia); escrever(x); escrever(resultado);\n"
    )
    ast = parse(fonte)
    assert ast is not None
    with contextlib.redirect_stdout(io.StringIO()):
        interp = Interpreter().interpretar(ast)
        maquina = _na_gvm(fonte)
    assert maquina.call_log == interp.call_log == ["chamada", "ola"]
    assert maquina.recipients == interp.recipients == {"resultado": 42}
    saida, erro, _, _ = _nos_dois(fonte)
    assert (saida, erro) == ("5\n[1, 2]\n[1, 2, 3]\n20\n42\n", None)
    # INS: a funcao chamada nao enxerga as variaveis de fora
    _, erro, linha, _ = _nos_dois(
        "Int fora = 1;\nfuncao ve() { retorna fora; }\nescrever(INS.ve());"
    )
    assert (erro, linha) == ("variavel 'fora' nao definida", 2)


# ---------------------------------------------------------------- recusas


@pytest.mark.parametrize(
    "fonte, trecho, linha",
    [
        (
            "Int x = 1;\nclasse A { Int v = 0; }",
            "classe nao e suportado pela maquina virtual v0.1: A (linha 2)",
            2,
        ),
        (
            '\nimportar "m.guru" como m;',
            "importar nao e suportado pela maquina virtual v0.1 (linha 2)",
            2,
        ),
        (
            "Int x = 1;\n\nparalelo { x = 2; }",
            "paralelo: PARALLELIZE esta reservado",
            3,
        ),
        (
            "$$bloco$$\n¡codigo!\nInt x = 1;\n!/codigo!\n$$compensacao$$\n$$erro]\n"
            "Int y = 2;\n$$/erro$$\n$$/compensacao$$\n$$/bloco$$\n",
            "bloco de compensacao: COMPENSATE esta reservado",
            1,
        ),
        (
            "$$bloco$$\n¡codigo!\nInt x = 1;\n!/codigo!\n$$subescritas$$\n¿python?\n"
            "print(1)\n?/python?\n$$/subescritas$$\n$$/bloco$$\n",
            "subescrita em outra linguagem nao e suportado pela maquina virtual v0.1",
            None,
        ),
        (
            "funcao f() { retorna super.g(); }",
            "super nao e suportado pela maquina virtual v0.1 (linha 1)",
            1,
        ),
    ],
)
def test_construcao_fora_da_gvm_e_recusada_na_compilacao(fonte, trecho, linha):
    assert parse(fonte) is not None, "o caso precisa ser um programa valido"
    with pytest.raises(ErroDeCompilacao) as erro:
        compilar_fonte(fonte, "p.guru")
    assert trecho in str(erro.value)
    assert erro.value.arquivo == "p.guru"
    if linha is not None:
        assert erro.value.linha == linha
        assert f"(linha {linha})" in str(erro.value)


def test_erro_de_sintaxe_na_compilacao():
    with pytest.raises(GuruDevError) as erro:
        compilar_fonte("Int x = ;", "p.guru")
    assert "erro de sintaxe" in str(erro.value) and erro.value.linha == 1
    assert not isinstance(erro.value, ErroDeCompilacao)


# ---------------------------------------------------------------- GuruMatrix


PROGRAMA_COM_BLOCOS = (
    "Int fora = 1;\n"
    + BLOCO.format(
        atributos='[nivel="ontologico"]\n[clave="Ciência"]\n[ont="relacao"]\n'
        '[paradigma="funcional"]\n[tempo="execucao_linear"]',
        codigo="funcao dobro(Int x) { retorna x * 2; }\nescrever(dobro(fora));",
    )
    + BLOCO.format(
        atributos='[nivel="holistico"]\n[clave="geral"]\n[paradigma="qiskit"]',
        codigo="escrever(dobro(21));",
    )
)


def test_coordenadas_contam_a_partir_de_1_e_ausente_fica_ausente():
    programa = compilar_fonte(PROGRAMA_COM_BLOCOS, "p.guru")
    primeira, segunda = programa.coordenadas
    assert primeira.indices == (4, 2, 7, 3, 2)
    assert primeira.texto() == "GuruMatrix[4][2][7][3][2]"
    assert programa.rotulos_da_coordenada(0) == (
        "relacao",
        "ciencia",
        "ontologico",
        "execucao_linear",
        "funcional",
    )
    # nivel 8 a 13 e "geral" sao anotacoes; nada e inventado para o que falta
    assert segunda.indices == (None, None, None, None, 7)
    assert segunda.anotacoes == (("clave", "geral"), ("nivel", "holistico"))
    assert programa.paradigmas[6] == "qiskit"

    texto = serializar(programa).decode("utf-8")
    assert (
        "C0001: i=4 j=2 k=7 t=3 l=2 | L2 | ontology=relacao clave=ciencia "
        "hermeneutics=ontologico time=execucao_linear | -" in texto
    )
    assert (
        "C0002: i=- j=- k=- t=- l=7 | L15 | ontology=- clave=- hermeneutics=- "
        "time=- | clave=geral nivel=holistico" in texto
    )
    assert 'P0007: "qiskit"' in texto


def test_cada_instrucao_guarda_linha_e_coordenada():
    programa = compilar_fonte(PROGRAMA_COM_BLOCOS, "p.guru")
    principal = programa.blocos[0].instrucoes
    assert principal[0].coord is None and principal[0].linha == 1
    dentro = [i for i in principal if i.coord == 0]
    assert dentro and dentro[0].op == "TAG" and dentro[0].args == (0,)
    assert {i.linha for i in dentro} >= {12}
    # a funcao declarada no bloco carrega a coordenada dele
    funcao = programa.blocos[1].instrucoes
    assert all(i.coord == 0 for i in funcao)
    assert any(i.linha == 11 for i in funcao)
    texto = serializar(programa).decode("utf-8")
    for linha in texto.split("\n"):
        if linha.startswith("  INSTR: "):
            assert linha.rsplit(" | ", 1)[1].split()[0][0] in "LH"
            assert linha.rsplit(" ", 1)[1] in ("-", "C0001", "C0002")


def test_valor_fora_dos_eixos_e_erro_com_linha_na_compilacao():
    fonte = BLOCO.format(
        atributos='[nivel="literal"]\n[clave="banana"]', codigo="Int x = 1;"
    )
    with pytest.raises(ErroDeEixo) as erro:
        compilar_fonte(fonte, "p.guru")
    assert 'clave="banana" esta fora do eixo j' in str(erro.value)
    assert "(linha 4)" in str(erro.value) and erro.value.linha == 4
    with pytest.raises(ErroDeEixo, match='nivel="basico" esta fora do eixo k'):
        compilar_fonte(BLOCO.format(atributos='[nivel="basico"]', codigo="Int x = 1;"))


def test_a_matriz_nunca_muda_o_resultado_e_o_rastro_conta_visitas():
    sem = (
        "funcao dobro(Int x) { retorna x * 2; "
        "}\nescrever(dobro(1));\nescrever(dobro(21));"
    )
    com = PROGRAMA_COM_BLOCOS
    saida_sem, _, _, _ = _nos_dois(
        "Int fora = 1;\n" + sem.replace("dobro(1)", "dobro(fora)")
    )
    saida_com, erro, _, _ = _nos_dois(com)
    assert erro is None and saida_com == saida_sem == "2\n42\n"
    with contextlib.redirect_stdout(io.StringIO()):
        maquina = _na_gvm(com)
    assert maquina.rastro() == [
        (1, "GuruMatrix[4][2][7][3][2]", 2, 1),
        (2, "GuruMatrix[-][-][-][-][7]", 15, 1),
    ]


# ---------------------------------------------------------------- arquivo .gurub


def test_cabecalho_e_rodape_do_gurub():
    dados = serializar(compilar_fonte("escrever(1);", "p.guru"))
    linhas = dados.decode("utf-8").split("\n")
    assert linhas[:6] == [
        "[HEADER]",
        "Signature: GURU",
        "Version: 0.1.1",
        "Encoding: UTF-8",
        'Compiler: "GuruCompiler 1.0 (GuruMatrix 5D Ready)"',
        'Source: "p.guru"',
    ]
    for secao in ("[CONTEXT]", "[CONSTANTS]", "[CODEBLOCKS]", "[FOOTER]"):
        assert linhas.count(secao) == 1
    rodape = linhas[linhas.index("[FOOTER]") + 1 :]
    assert rodape[0] == "Authorship: -"
    assert rodape[1].startswith("SHA-256: ") and rodape[2:] == [""]
    # no rodape, autoria nao leva o rotulo Signature
    assert not any(linha.startswith("Signature") for linha in rodape)
    corpo = dados[: dados.rindex(b"SHA-256: ")]
    assert rodape[1] == "SHA-256: " + hashlib.sha256(corpo).hexdigest()


def test_autoria_e_gravada_e_lida():
    programa = compilar_fonte("escrever(1);", "p.guru")
    programa.autoria = 'Guilherme "Guru" Machado ção'
    dados = serializar(programa)
    assert 'Authorship: "Guilherme \\"Guru\\" Machado ção"' in dados.decode("utf-8")
    assert desserializar(dados).autoria == programa.autoria


@pytest.mark.parametrize(
    "fonte",
    [
        PROGRAMA_COM_BLOCOS,
        'escrever("aspas \\" barra \\\\ quebra \\n tab \\t ção 日本 😀");',
        "escrever(0.1 + 0.2); escrever(10.0 / 3); escrever(0.0 "
        "- 0.0); escrever(123456789012345678901234567890);",
        'funcao f(Int a = 1, String b = "x") -> '
        "String { retorna b + a; } escrever(f());",
    ],
)
def test_gurub_e_estavel_ida_e_volta(fonte):
    programa = compilar_fonte(fonte, "p.guru")
    dados = serializar(programa)
    lido = desserializar(dados)
    assert serializar(lido) == dados
    assert _saida(lambda: GVM().executar(lido)) == _saida(
        lambda: GVM().executar(programa)
    )
    _nos_dois(fonte)


def test_opcodes_documentados_como_acrescimo():
    assert set(ir.OPCODES_DA_ESPECIFICACAO) == {"LOAD", "JUMP", "CALL", "RETURN", "TAG"}
    assert set(ir.OPCODES) == set(ir.OPCODES_DA_ESPECIFICACAO) | set(
        ir.OPCODES_ACRESCIDOS
    )
    assert (
        "COMPENSATE" in ir.OPCODES_RESERVADOS and "PARALLELIZE" in ir.OPCODES_RESERVADOS
    )
    assert not set(ir.OPCODES) & set(ir.OPCODES_RESERVADOS)
    with open(
        os.path.join(RAIZ, "docs", "GVM_IMPLEMENTACAO_v0.1.md"), encoding="utf-8"
    ) as f:
        documento = f.read()
    for nome in ir.OPCODES:
        assert f"`{nome}`" in documento, f"opcode {nome} sem documentacao"


# ---------------------------------------------------------------- carregador


def _reassinar(texto):
    """Recalcula o SHA-256, como faria quem adultera o arquivo de proposito."""
    corpo = texto[: texto.rindex("SHA-256: ")].encode("utf-8")
    return corpo + f"SHA-256: {hashlib.sha256(corpo).hexdigest()}\n".encode("ascii")


BASE = serializar(
    compilar_fonte(
        "funcao f(Int a, Int b = 2) -> Int { retorna a + b; }\n"
        "Array l = [1, 2];\npara (Int v : l) { se (v > 1) { escrever(f(v)); } }\n"
        'Object o = {"k": 1}; escrever(o.k);\n',
        "p.guru",
    )
).decode("utf-8")


def test_base_do_carregador_e_valida():
    assert _saida(lambda: GVM().executar(desserializar(BASE.encode("utf-8")))) == (
        "4\n1\n",
        None,
        None,
        None,
    )


@pytest.mark.parametrize(
    "dados, trecho",
    [
        (b"", "falta a quebra de linha final"),
        (b"\n", "falta a linha SHA-256"),
        (b"\xff\xfe\n", "nao esta em UTF-8"),
        (BASE.encode("utf-8")[:-1], "falta a quebra de linha final"),
        (BASE.encode("utf-8")[:200] + b"\n", "falta a linha SHA-256"),
        (BASE.replace("K0001", "K0002", 1).encode("utf-8"), "o SHA-256 nao confere"),
        (BASE.replace("\n", "\r\n").encode("utf-8"), "CRLF"),
        (pickle.dumps({"a": 1}), "arquivo .gurub invalido"),
        (b"\x80\x04\x95" + b"A" * 64 + b"\n", "arquivo .gurub invalido"),
    ],
)
def test_carregador_recusa_arquivo_corrompido(dados, trecho):
    with pytest.raises(ErroDeGurub) as erro:
        desserializar(dados)
    assert trecho in str(erro.value)


ADULTERACOES = [
    ("Signature: GURU", "Signature: EVIL", "Signature deve ser GURU"),
    ("Version: 0.1.1", "Version: 9.9", "versao '9.9' nao suportada"),
    ("Encoding: UTF-8", "Encoding: latin-1", "Encoding deve ser UTF-8"),
    ("[CONTEXT]", "[CONSTANTS]", "esperado '[CONTEXT]'"),
    ("Paradigms: 6", "Paradigms: 5", "esperado o campo 'Coordinates'"),
    ('P0001: "orientado_a_objetos"', 'P0001: "outro"', "seis primeiros paradigmas"),
    ("Coordinates: 0", "Coordinates: 3", "coordenada malformada"),
    ("  INSTR: HALT |", "  INSTR: COMPENSATE |", "opcode COMPENSATE esta reservado"),
    ("  INSTR: HALT |", "  INSTR: PARALLELIZE |", "opcode PARALLELIZE esta reservado"),
    ("  INSTR: HALT |", "  INSTR: EVAL |", "opcode desconhecido: 'EVAL'"),
    ("  INSTR: HALT |", "  INSTR: __import__ |", "instrucao malformada"),
    ("  INSTR: HALT |", "  INSTR: POP |", "nao termina em RETURN, HALT, RAISE ou JUMP"),
    ("  INSTR: HALT |", "  INSTR: RETURN |", "RETURN no bloco principal"),
    ("  INSTR: BUILD_LIST 2 |", "  INSTR: BUILD_LIST 9 |", "pilha insuficiente"),
    ("  INSTR: BUILD_LIST 2 |", "  INSTR: BUILD_LIST 2 2 |", "espera 1 operando"),
    ("  INSTR: BUILD_LIST 2 |", "  INSTR: BUILD_LIST -2 |", "operando invalido"),
    (
        "  INSTR: BUILD_LIST 2 |",
        "  INSTR: BUILD_LIST 99999999 |",
        "quantidade fora do limite",
    ),
    ("  INSTR: ITER |", "  INSTR: POP |", "pilha"),
    ("  INSTR: PUSH_SCOPE |", "  INSTR: POP_SCOPE |", "POP_SCOPE sem escopo aberto"),
    ("  INSTR: DEFINE B0002 0 |", "  INSTR: DEFINE B0009 0 |", "bloco inexistente"),
    (
        "  INSTR: DEFINE B0002 0 |",
        "  INSTR: DEFINE B0001 0 |",
        "o bloco nao e de funcao",
    ),
    ("  INSTR: DEFINE B0002 0 |", "  INSTR: DEFINE K0002 0 |", "referencia invalida"),
    ("  INSTR: DEFINE B0002 0 |", "  INSTR: DEFINE B0002 7 |", "marca invalida"),
    ("BLOCK 0002: FUNC", "BLOCK 0002: MAIN", "campos do bloco nao conferem"),
    ("BLOCK 0002: FUNC", "BLOCK 0007: FUNC", "fora de ordem"),
    ("Count: 3\nBLOCK", "Count: 2\nBLOCK", "esperado '[FOOTER]'"),
    ("Authorship: -", "Authorship: sem aspas", "esperado texto entre aspas"),
    ("Authorship: -", 'Authorship: "a"\nExtra: 1', "conteudo inesperado"),
    ("Authorship: -", "Signature: Founder=X", "esperado o campo 'Authorship'"),
]


@pytest.mark.parametrize("velho, novo, trecho", ADULTERACOES)
def test_carregador_valida_arquivo_adulterado_e_reassinado(velho, novo, trecho):
    assert velho in BASE, velho
    with pytest.raises(ErroDeGurub) as erro:
        desserializar(_reassinar(BASE.replace(velho, novo, 1)))
    assert trecho in str(erro.value), str(erro.value)


def test_carregador_valida_saltos_constantes_e_nomes_internos():
    import re

    alvo = re.search(r"  INSTR: JUMP @(\d+) \|", BASE).group(0)
    carga = re.search(r"  INSTR: LOAD K\d+ \|", BASE).group(0)
    casos = [
        (alvo, "  INSTR: JUMP @9999 |", "alvo de salto fora do bloco"),
        (alvo, "  INSTR: JUMP @0 |", "alvo de salto invalido"),
        (alvo, "  INSTR: JUMP @1 |", "inconsistentes entre caminhos"),
        (carga, "  INSTR: LOAD K9999 |", "constante inexistente"),
    ]
    for velho, novo, trecho in casos:
        with pytest.raises(ErroDeGurub) as erro:
            desserializar(_reassinar(BASE.replace(velho, novo, 1)))
        assert trecho in str(erro.value), str(erro.value)
    # GET_PROP com nome interno nao sai do compilador e nao entra pelo carregador
    interno = BASE.replace('str "k"', 'str "__class__"')
    with pytest.raises(ErroDeGurub, match="nome interno em acesso a membro"):
        desserializar(_reassinar(interno))


def test_carregador_recusa_constante_malformada():
    for velho, novo in [
        ("K0001: ", "K0001: obj {}\nK0001: "),
        ("int 1\n", "int 1+1\n"),
        ("int 1\n", "int 0x10\n"),
        ("int 2\n", "float __import__('os')\n"),
        ('str "f"', "str 'f'"),
        ('str "f"', 'str "f" + "g"'),
        ('str "f"', "str [1]"),
    ]:
        assert velho in BASE, velho
        with pytest.raises(ErroDeGurub):
            desserializar(_reassinar(BASE.replace(velho, novo, 1)))


def test_rotulo_que_nao_confere_com_o_indice_e_recusado():
    texto = serializar(compilar_fonte(PROGRAMA_COM_BLOCOS, "p.guru")).decode("utf-8")
    for velho, novo, trecho in [
        ("ontology=relacao", "ontology=acao", "rotulo de eixo nao confere"),
        ("C0001: i=4 ", "C0001: i=11 ", "fora do eixo i"),
        ("C0001: i=4 ", "C0001: i=0 ", "indice de eixo invalido"),
        (" l=7 |", " l=8 |", "fora do eixo l"),
        ("| clave=geral nivel=holistico", "| nivel=basico", "anotacao desconhecida"),
    ]:
        assert velho in texto, velho
        with pytest.raises(ErroDeGurub) as erro:
            desserializar(_reassinar(texto.replace(velho, novo, 1)))
        assert trecho in str(erro.value), str(erro.value)


def test_mutacoes_aleatorias_nunca_vazam_excecao_do_python():
    """Entrada nao confiavel: o pior resultado aceito e um GuruDevError."""
    sorteio = random.Random(20261226)
    linhas = BASE.split("\n")
    fragmentos = [
        "K0001",
        "K0099",
        "B0002",
        "@1",
        "@99",
        "-",
        "0",
        "9",
        "CALL",
        "POP",
        "RETURN",
        "JUMP",
        "FOR_NEXT",
        "SET_INDEX",
        "ITER",
        "L0",
        "H7",
        "C0001",
        "__class__",
        "\x00",
        "é",
        " ",
        "|",
        "1e999",
        "int",
        "str",
        '"',
    ]
    aceitos = recusados = 0
    for _ in range(1500):
        mutado = list(linhas)
        for _ in range(sorteio.randint(1, 3)):
            posicao = sorteio.randrange(len(mutado) - 2)
            partes = mutado[posicao].split(" ")
            acao = sorteio.randrange(4)
            if acao == 0 and partes:
                partes[sorteio.randrange(len(partes))] = sorteio.choice(fragmentos)
                mutado[posicao] = " ".join(partes)
            elif acao == 1:
                del mutado[posicao]
            elif acao == 2:
                mutado.insert(posicao, sorteio.choice(mutado))
            else:
                mutado[posicao], mutado[posicao - 1] = (
                    mutado[posicao - 1],
                    mutado[posicao],
                )
        dados = _reassinar("\n".join(mutado))
        try:
            programa = desserializar(dados)
        except ErroDeGurub:
            recusados += 1
            continue
        aceitos += 1
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                GVM(max_passos=2000).executar(programa)
        except GuruDevError:
            pass
    assert recusados > 1000 and aceitos > 0, (aceitos, recusados)


def test_implementacao_nao_usa_pickle_eval_nem_exec():
    import re

    for nome in ("ir.py", "compilador.py", "gurub.py", "gvm.py", "operadores.py"):
        with open(os.path.join(RAIZ, "gurudev", nome), encoding="utf-8") as f:
            codigo = f.read()
        assert not re.search(r"import\s+(pickle|marshal|shelve)", codigo), nome
        assert not re.search(r"\b(pickle|marshal|shelve)\.", codigo), nome
        assert not re.search(
            r"(?<![.\w])(eval|exec|compile|__import__)\s*\(", codigo
        ), nome
        assert "getattr(obj" not in codigo, nome


def test_programa_invalido_montado_a_mao_e_recusado_antes_de_executar():
    programa = ir.ProgramaIR(fonte="x")
    programa.blocos.append(
        ir.BlocoIR(instrucoes=[ir.Instrucao("POP"), ir.Instrucao("HALT")])
    )
    with pytest.raises(ir.ErroDeIR, match="POP com pilha insuficiente"):
        GVM().executar(programa)
    with pytest.raises(ir.ErroDeIR):
        GVM().executar("nao e programa")


# ---------------------------------------------------------------- CLI


def test_compilar_grava_ao_lado_do_fonte_e_executar_aceita_argumentos(tmp_path):
    fonte = tmp_path / "prog.guru"
    fonte.write_text(
        'escrever(args().juntar("|"));\nsair(tamanho(args()));\n', encoding="utf-8"
    )
    r = _cli("compilar", str(fonte))
    assert r.returncode == 0, r.stdout + r.stderr
    gurub = tmp_path / "prog.gurub"
    assert gurub.is_file() and "prog.gurub" in r.stdout
    assert carregar(str(gurub)).fonte == "prog.guru"

    r = _cli("executar", str(gurub), "a", "--b", "-c", "--", "--rastro")
    assert (r.stdout, r.returncode) == ("a|--b|-c|--|--rastro\n", 5)
    interpretado = _cli("run", str(fonte), "a", "--b", "-c", "--", "--rastro")
    assert (interpretado.stdout, interpretado.returncode) == (r.stdout, r.returncode)


def test_compilar_com_saida_e_autoria(tmp_path):
    fonte = tmp_path / "p.guru"
    fonte.write_text("escrever(1);\n", encoding="utf-8")
    destino = tmp_path / "outro.gurub"
    r = _cli("compilar", f"--saida={destino}", "--autoria", "Ana Autora", str(fonte))
    assert r.returncode == 0, r.stdout
    assert not (tmp_path / "p.gurub").exists()
    assert carregar(str(destino)).autoria == "Ana Autora"
    assert _cli("executar", str(destino)).stdout == "1\n"
    r = _cli("compilar", f"--saida={tmp_path / 'x.txt'}", str(fonte))
    assert r.returncode == 1 and "--saida espera um arquivo .gurub" in r.stdout


@pytest.mark.parametrize(
    "fonte, trecho",
    [
        (
            "Int x = 1;\nclasse A { }\n",
            "classe nao e suportado pela maquina virtual v0.1: A (linha 2)",
        ),
        (
            'importar "m.guru" como m;\n',
            "importar nao e suportado pela maquina virtual v0.1 (linha 1)",
        ),
        ("Int x = 1;\nInt y = ;\n", "linha 2"),
        (
            BLOCO.format(atributos='[clave="banana"]', codigo="Int x = 1;"),
            'clave="banana" esta fora do eixo j da GuruMatrix '
            "(campo do saber ou relacao semantica) (linha 3)",
        ),
    ],
)
def test_compilar_recusa_com_linha_e_nao_grava(tmp_path, fonte, trecho):
    arquivo = tmp_path / "p.guru"
    arquivo.write_text(fonte, encoding="utf-8")
    r = _cli("compilar", str(arquivo))
    assert r.returncode == 1
    assert trecho in r.stdout, r.stdout
    assert "nada foi gravado" in r.stdout
    assert not (tmp_path / "p.gurub").exists()
    assert "Traceback" not in r.stdout + r.stderr


def test_executar_mostra_erro_com_linha_do_fonte(tmp_path):
    fonte = tmp_path / "p.guru"
    fonte.write_text('escrever("a");\n\nescrever(1 / 0);\n', encoding="utf-8")
    assert _cli("compilar", str(fonte)).returncode == 0
    r = _cli("executar", str(tmp_path / "p.gurub"))
    assert r.returncode == 1
    assert r.stdout == (
        "a\ngurudev: erro em runtime — GuruDevError: divisao por zero (linha 3)\n"
        "  em p.guru, linha 3\n"
    )
    assert "Traceback" not in r.stdout + r.stderr


def test_executar_recusa_arquivo_invalido_ausente_ou_de_outro_tipo(tmp_path):
    fonte = tmp_path / "p.guru"
    fonte.write_text("escrever(1);\n", encoding="utf-8")
    _cli("compilar", str(fonte))
    gurub = tmp_path / "p.gurub"
    gurub.write_bytes(gurub.read_bytes().replace(b"escrever", b"ESCREVER"))
    r = _cli("executar", str(gurub))
    assert r.returncode == 1
    assert "arquivo .gurub invalido: o SHA-256 nao confere" in r.stdout
    assert "Traceback" not in r.stdout + r.stderr
    gurub.write_bytes(pickle.dumps([1, 2, 3]))
    r = _cli("executar", str(gurub))
    assert r.returncode == 1 and "arquivo .gurub invalido" in r.stdout

    r = _cli("executar", str(tmp_path / "nao_ha.gurub"))
    assert r.returncode == 1 and "nao encontrado" in r.stdout
    r = _cli("executar", str(fonte))
    assert r.returncode == 1 and "esperado arquivo .gurub" in r.stdout
    r = _cli("executar")
    assert r.returncode == 1 and "especifique um arquivo .gurub" in r.stdout
    r = _cli("compilar", str(gurub))
    assert r.returncode == 1 and "esperado arquivo .guru" in r.stdout
    r = _cli("compilar", "--nao-existe", str(fonte))
    assert r.returncode == 1 and "opcao desconhecida" in r.stdout


def test_executar_com_rastro_restricoes_e_recursao(tmp_path):
    fonte = tmp_path / "p.guru"
    fonte.write_text(PROGRAMA_COM_BLOCOS, encoding="utf-8")
    assert _cli("compilar", str(fonte)).returncode == 0
    gurub = str(tmp_path / "p.gurub")
    assert _cli("executar", gurub).stdout == "2\n42\n"  # so a saida do programa
    r = _cli("executar", "--rastro", gurub)
    assert r.stdout.startswith("2\n42\n")
    assert "C0001 GuruMatrix[4][2][7][3][2] linha 2: 1 visita(s)" in r.stdout
    assert "C0002 GuruMatrix[-][-][-][-][7] linha 15: 1 visita(s)" in r.stdout

    arquivos = tmp_path / "a.guru"
    arquivos.write_text('escrever_arquivo("s.txt", "x");\n', encoding="utf-8")
    _cli("compilar", str(arquivos))
    r = _cli("executar", "--sem-arquivos", str(tmp_path / "a.gurub"), cwd=str(tmp_path))
    assert r.returncode == 1 and "acesso a arquivos nao permitido" in r.stdout
    r = _cli("executar", str(tmp_path / "a.gurub"), cwd=str(tmp_path))
    assert r.returncode == 0 and (tmp_path / "s.txt").read_text(encoding="utf-8") == "x"

    fundo = tmp_path / "r.guru"
    fundo.write_text(
        "funcao desce(Int n) -> Int { se (n == 0) { retorna 0; } "
        "retorna 1 + desce(n - 1); }\nescrever(desce(900));\nescrever(desce(5000));\n",
        encoding="utf-8",
    )
    _cli("compilar", str(fundo))
    r = _cli("executar", str(tmp_path / "r.gurub"))
    assert r.returncode == 1 and r.stdout.startswith("900\n")
    assert "profundidade maxima de recursao excedida" in r.stdout
    r = _cli("executar", "--max-recursao=6000", str(tmp_path / "r.gurub"))
    if pilha.cabe_na_pilha(6000):
        assert (r.returncode, r.stdout) == (0, "900\n5000\n")
    else:  # Windows com Python 3.10
        assert r.returncode == 1 and "nao comporta 6000 chamadas" in r.stderr
    r = _cli("executar", "--max-passos=10", str(tmp_path / "r.gurub"))
    assert r.returncode == 1 and "limite de 10 passos" in r.stdout


def test_executar_arquivo_pela_api(tmp_path):
    destino = str(tmp_path / "p.gurub")
    gravar(compilar_fonte("escrever(6 * 7);", "p.guru"), destino)
    saida, erro, _, _ = _saida(lambda: executar_arquivo(destino))
    assert (saida, erro) == ("42\n", None)
    with pytest.raises(GuruDevError, match="arquivo nao encontrado"):
        executar_arquivo(str(tmp_path / "nao_ha.gurub"))
