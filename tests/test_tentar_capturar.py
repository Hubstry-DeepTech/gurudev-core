"""tentar { ... } capturar (erro) { ... } (LING-08).

Captura so erro da linguagem. Nao captura sair(), return, break, continue,
estouro de recursao nem defeito do interpretador. Convive com a compensacao
do [bloco]: o `tentar` mais interno trata primeiro; o que ele nao trata, ou
o que falha dentro de `capturar`, sobe.
"""

import os
import subprocess
import sys

import pytest

from gurudev import GuruDevError, Interpreter, Permissoes, compilar_fonte, interpretar
from gurudev import gurumatrix as gm
from gurudev import operadores
from gurudev.ast_nodes import Tentar
from gurudev.compilador import ErroDeCompilacao
from gurudev.erros import estouro_de_recursao
from gurudev.parser import parse, parse_com_erros
from gurudev.verificacao import verificar_arquivo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", *map(str, args)],
        cwd=cwd or RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
    )


def _saida(codigo, capsys, **opcoes):
    ast = parse(codigo)
    assert ast is not None, codigo
    interp = Interpreter(**opcoes).interpretar(ast)
    return capsys.readouterr().out.splitlines(), interp


def _bloco(codigo, compensacao):
    return (
        f"$$bloco$$\n¡codigo!\n{codigo}\n!/codigo!\n"
        f"$$compensacao$$\n$$erro]\n{compensacao}\n$$/erro$$\n$$/compensacao$$\n"
        "$$/bloco$$\n"
    )


# ---------------------------------------------------------------- captura


def test_captura_o_erro_e_segue_adiante(capsys):
    linhas, _ = _saida(
        'escrever("antes");\n'
        "tentar {\n"
        '    escrever("dentro");\n'
        "    Int x = 1 / 0;\n"
        '    escrever("nao chega");\n'
        "} capturar (erro) {\n"
        "    escrever(erro.mensagem);\n"
        "    escrever(erro.linha, erro.arquivo);\n"
        "    escrever(tipo_de(erro), tipo_de(erro.mensagem), tipo_de(erro.linha));\n"
        "}\n"
        'escrever("depois");\n',
        capsys,
    )
    assert linhas == [
        "antes",
        "dentro",
        "divisao por zero (linha 4)",
        "4 nulo",
        "Object String Int",
        "depois",
    ]


def test_sem_erro_o_capturar_nao_roda(capsys):
    linhas, _ = _saida(
        'tentar { escrever("a"); } capturar (e) { escrever("nao"); } escrever("b");',
        capsys,
    )
    assert linhas == ["a", "b"]


@pytest.mark.parametrize(
    "corpo, mensagem",
    [
        ("Int x = nada;", "variavel 'nada' nao definida"),
        ('Int x = "texto";', "tipo incompativel: variavel 'x' e Int, recebeu String"),
        (
            "escrever([1][5]);",
            "indice 5 fora dos limites: Array de tamanho 1 (linha 1)",
        ),
        ('escrever({"a": 1}["b"]);', "chave 'b' nao existe no objeto (linha 1)"),
        ('converter_int("abc");', "converter_int"),
        ("nao_existe();", "funcao 'nao_existe' indefinida"),
        ("constante Int c = 1; c = 2;", "'c' e constante e nao pode mudar"),
        ('ler_arquivo("x.txt");', "acesso a arquivos nao permitido"),
        ("sair(300);", "entre 0 e 255"),
        ("funcao f(Int a) { } f();", "funcao 'f' espera 1 argumento(s), recebeu 0"),
        ("classe A { } A a = A(); a.m();", "metodo 'm' nao existe na classe 'A'"),
        ("funcao f() { quebra; } f();", "break fora de laco"),
    ],
)
def test_erros_da_linguagem_sao_capturados(corpo, mensagem, capsys):
    linhas, interp = _saida(
        "tentar { " + corpo + ' } capturar (e) { escrever("ok:" + e.mensagem); }',
        capsys,
    )
    assert len(linhas) == 1 and linhas[0].startswith("ok:")
    assert mensagem in linhas[0]
    assert interp.codigo_saida is None


def test_linha_e_do_ponto_mais_interno_e_arquivo_vem_do_programa(tmp_path):
    prog = tmp_path / "p.guru"
    prog.write_text(
        "funcao primeiro(Array a) -> Int {\n"
        "    retorna a[0];\n"
        "}\n"
        "tentar {\n"
        "    escrever(primeiro([]));\n"
        "} capturar (erro) {\n"
        "    escrever(erro.linha);\n"
        "    escrever(erro.arquivo);\n"
        "}\n",
        encoding="utf-8",
    )
    r = _cli("run", "p.guru", cwd=tmp_path)
    assert (r.returncode, r.stdout, r.stderr) == (0, "2\np.guru\n", "")


def test_erro_capturado_e_um_object_comum(capsys):
    linhas, _ = _saida(
        "tentar { Int x = 1 / 0; } capturar (falha) {\n"
        '    escrever(falha.chaves(), falha["mensagem"].contem("zero"));\n'
        '    falha.mensagem = "trocada"; falha.extra = 1;\n'
        "    escrever(falha.mensagem, tamanho(falha));\n"
        "}",
        capsys,
    )
    assert linhas == ["['mensagem', 'linha', 'arquivo'] verdadeiro", "trocada 4"]


# ---------------------------------------------------------------- escopo e estado


def test_variaveis_do_corpo_e_do_capturar_nao_vazam(capsys):
    codigo = (
        'String erro = "de fora";\n'
        "tentar { Int dentro = 1; Int x = 1 / 0; }"
        " capturar (erro) { Int local = 2; escrever(tipo_de(erro)); }\n"
        "escrever(erro);\n"
    )
    linhas, interp = _saida(codigo, capsys)
    assert linhas == ["Object", "de fora"]
    for nome in ("dentro", "local"):
        with pytest.raises(GuruDevError, match="nao definida"):
            interp.env.get(nome)


def test_capturar_nao_desfaz_o_que_ja_foi_alterado(tmp_path, capsys):
    arquivo = str(tmp_path / "log.txt").replace("\\", "/")
    codigo = f"""
Int total = 0;
Array itens = [];
Object o = {{"n": 1}};
classe Conta {{ Int saldo = 10; funcao sacar(Int v) {{ this.saldo = this.saldo - v;
    Int z = 1 / 0; }} }}
Conta c = Conta();
tentar {{
    total = 5;
    itens.adicionar("a");
    o.n = 2;
    escrever_arquivo("{arquivo}", "gravado");
    c.sacar(3);
    total = 99;
}} capturar (erro) {{
    escrever("capturou");
}}
escrever(total, itens, o.n, c.saldo, ler_arquivo("{arquivo}"));
"""
    linhas, _ = _saida(codigo, capsys, permissoes=Permissoes.todas())
    assert linhas == ["capturou", "5 ['a'] 2 7 gravado"]


def test_ambiente_e_restaurado_depois_do_erro():
    interp = Interpreter()
    interp.interpretar(parse("Int x = 1;"))
    ambiente = interp.env
    interp.interpretar(
        parse(
            "funcao f() { se (verdadeiro) { Int y = nada; } }"
            " tentar { f(); } capturar (e) { x = 2; }"
        )
    )
    assert interp.env is ambiente and interp.env.get("x") == 2
    assert interp._profundidade_chamada == 0
    with pytest.raises(GuruDevError, match="'outra' nao definida"):
        interp.interpretar(parse("tentar { f(); } capturar (e) { x = outra; }"))
    assert interp.env is ambiente and interp._profundidade_chamada == 0


# ---------------------------------------------------------------- aninhamento


def test_o_tentar_mais_interno_trata_primeiro(capsys):
    linhas, _ = _saida(
        "tentar {\n"
        '    tentar { Int x = 1 / 0; } capturar (e) { escrever("interno"); }\n'
        '    escrever("segue");\n'
        '} capturar (e) { escrever("externo"); }\n',
        capsys,
    )
    assert linhas == ["interno", "segue"]


def test_erro_dentro_do_capturar_sobe_para_o_tentar_de_fora(capsys):
    linhas, _ = _saida(
        "tentar {\n"
        "    tentar {\n"
        "        Int x = 1 / 0;\n"
        "    } capturar (e) {\n"
        '        escrever("interno", e.linha);\n'
        "        Int y = nada;\n"
        "    }\n"
        '    escrever("nao chega");\n'
        "} capturar (e) {\n"
        '    escrever("externo", e.linha, e.mensagem);\n'
        "}\n",
        capsys,
    )
    assert linhas == ["interno 3", "externo 6 variavel 'nada' nao definida"]


def test_erro_dentro_do_capturar_sem_tentar_de_fora_encerra_com_a_linha(capsys):
    with pytest.raises(GuruDevError, match="variavel 'nada' nao definida") as erro:
        interpretar(
            "tentar {\n    Int x = 1 / 0;\n} capturar (e) {\n    Int y = nada;\n}\n"
        )
    assert erro.value.linha == 4
    # o erro ja tratado nao vem junto como contexto do novo
    assert erro.value.__context__ is None


def test_tentar_dentro_de_funcao_laco_e_metodo(capsys):
    codigo = """
funcao seguro(Int d) -> Float {
    tentar { retorna 10 / d; } capturar (e) { retorna -1; }
    retorna -2;
}
classe K {
    Int n = 0;
    funcao m() { tentar { Int z = nada; } capturar (e) { this.n = 1; } }
}
K k = K(); k.m();
Float soma = 0;
para (Int d : [1, 0, 5]) {
    tentar { soma = soma + 10 / d; } capturar (e) { soma = soma + 100; }
}
escrever(seguro(2), seguro(0), k.n, soma);
"""
    linhas, _ = _saida(codigo, capsys)
    assert linhas == ["5 -1 1 112"]


# ---------------------------------------------------------------- o que nao captura


def test_sair_nao_e_capturado(capsys):
    linhas, interp = _saida(
        'tentar { escrever("antes"); sair(3); escrever("nao"); }'
        ' capturar (e) { escrever("capturou"); } escrever("fim");',
        capsys,
    )
    assert linhas == ["antes"]
    assert interp.codigo_saida == 3


def test_sair_dentro_do_capturar_encerra(capsys):
    linhas, interp = _saida(
        'tentar { Int x = 1 / 0; } capturar (e) { sair(4); } escrever("fim");', capsys
    )
    assert linhas == [] and interp.codigo_saida == 4


def test_return_break_e_continue_atravessam_o_tentar(capsys):
    codigo = """
funcao f() -> Int {
    tentar { retorna 1; } capturar (e) { escrever("capturou"); }
    retorna 2;
}
escrever(f());
Int i = 0;
enquanto (verdadeiro) {
    i = i + 1;
    tentar {
        se (i < 3) { continua; }
        quebra;
    } capturar (e) { escrever("capturou"); }
    escrever("nao chega");
}
escrever(i);
para (Int v : [1, 2, 3]) {
    tentar { Int z = 1 / 0; } capturar (e) { se (v == 2) { quebra; } continua; }
}
escrever("fim");
"""
    linhas, _ = _saida(codigo, capsys)
    assert linhas == ["1", "3", "fim"]


@pytest.mark.parametrize(
    "oracao, mensagem",
    [
        ("quebra;", "break fora de laco"),
        ("continua;", "continue fora de laco"),
        ("retorna 1;", "return fora de funcao"),
    ],
)
def test_sinal_fora_de_lugar_dentro_do_tentar_continua_sendo_erro(
    oracao, mensagem, capsys
):
    with pytest.raises(GuruDevError, match=mensagem) as erro:
        interpretar(
            "tentar {\n" + oracao + '\n} capturar (e) { escrever("capturou"); }'
        )
    assert erro.value.linha == 2
    assert capsys.readouterr().out == ""


RECURSAO = "funcao desce(Int n) -> Int { retorna desce(n + 1); }\n"
RECURSAO_MAPEAR = (
    "funcao desce(Int n) { Array r = [n + 1].mapear(desce); retorna r; }\n"
)


@pytest.mark.parametrize(
    "funcao", [RECURSAO, RECURSAO_MAPEAR], ids=["simples", "mapear"]
)
def test_estouro_de_recursao_nao_e_capturado(funcao, capsys):
    codigo = (
        funcao
        + 'tentar { desce(0); } capturar (e) { escrever("capturou"); }'
        + ' escrever("depois");'
    )
    with pytest.raises(GuruDevError, match="profundidade maxima de recursao") as erro:
        interpretar(codigo)
    assert erro.value.capturavel is False
    assert capsys.readouterr().out == ""


def test_estouro_de_recursao_passa_por_tentar_em_qualquer_nivel(capsys):
    codigo = (
        "funcao desce(Int n) -> Int {\n"
        '    tentar { retorna desce(n + 1); } capturar (e) { escrever("capturou"); }\n'
        "    retorna 0;\n"
        "}\n"
        "desce(0);\n"
    )
    with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
        interpretar(codigo)
    assert capsys.readouterr().out == ""


def test_recursao_dentro_do_limite_e_erro_comum_no_fundo_dela(capsys):
    codigo = (
        "funcao desce(Int n) -> Int { se (n == 0) { retorna 1 / 0; }"
        " retorna desce(n - 1); }\n"
        "tentar { desce(50); } capturar (e) { escrever(e.mensagem); }\n"
    )
    linhas, interp = _saida(codigo, capsys)
    assert linhas == ["divisao por zero (linha 1)"]
    assert interp._profundidade_chamada == 0


def test_pilha_esgotada_dentro_de_nativa_nao_e_capturada(capsys):
    interp = Interpreter()

    def funda():
        raise estouro_de_recursao("funda(): estrutura circular ou profunda demais")

    interp.nativas["funda"] = funda
    with pytest.raises(GuruDevError, match="profunda demais"):
        interp.interpretar(
            parse('tentar { funda(); } capturar (e) { escrever("capturou"); }')
        )
    assert capsys.readouterr().out == ""
    assert GuruDevError("comum").capturavel is True


@pytest.mark.parametrize("excecao", [KeyError, RuntimeError, AttributeError, TypeError])
def test_defeito_interno_do_interpretador_nao_e_capturado(excecao, monkeypatch, capsys):
    def defeito(*a, **k):
        raise excecao("defeito interno simulado")

    monkeypatch.setattr(operadores, "binario", defeito)
    with pytest.raises(excecao, match="defeito interno simulado"):
        interpretar('tentar { Int x = 1 + 1; } capturar (e) { escrever("capturou"); }')
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("metodo", ["mapear", "filtrar"])
@pytest.mark.parametrize(
    "excecao",
    [
        TypeError,
        ValueError,
        ArithmeticError,
        OverflowError,
        MemoryError,
        KeyError,
        RuntimeError,
    ],
)
def test_defeito_interno_dentro_de_mapear_e_filtrar_nao_e_capturado(
    metodo, excecao, monkeypatch, capsys
):
    def defeito(*a, **k):
        raise excecao("defeito interno simulado")

    monkeypatch.setattr(operadores, "binario", defeito)
    direto = f"Array r = [1].{metodo}(soma);"
    aninhado = (
        f"funcao fora(Int n) {{ retorna [n].{metodo}(soma); }}"
        f" Array r = [1].{metodo}(fora);"
    )
    for corpo in (direto, aninhado):
        with pytest.raises(excecao, match="defeito interno simulado"):
            interpretar(
                "funcao soma(Int n) { retorna n + 1; }\n"
                f'tentar {{ {corpo} }} capturar (e) {{ escrever("capturou"); }}'
            )
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("metodo", ["mapear", "filtrar"])
def test_erro_da_linguagem_dentro_de_mapear_e_filtrar_e_capturado(metodo, capsys):
    codigo = f"""
funcao divide(Int n) {{ retorna 10 / n; }}
funcao converte(String s) {{ retorna converter_int(s); }}
funcao sai(Int n) {{ sair(5); }}
tentar {{ Array r = [0].{metodo}(divide); }} capturar (e) {{ escrever(e.mensagem); }}
Array x = ["x"];
tentar {{ Array r = x.{metodo}(converte); }} capturar (e) {{ escrever(e.mensagem); }}
tentar {{ Array r = [1].{metodo}(5); }} capturar (e) {{ escrever(e.mensagem); }}
tentar {{ Array r = [1].{metodo}(sai); }} capturar (e) {{ escrever("capturou"); }}
"""
    linhas, interp = _saida(codigo, capsys)
    assert linhas == [
        "divisao por zero (linha 2)",
        "converter_int(): 'x' nao pode virar Int",
        f"{metodo}() espera funcao no argumento 1, recebeu Int",
    ]
    assert interp.codigo_saida == 5


# ---------------------------------------------------------------- compensacao


def test_erro_tratado_pelo_tentar_nao_aciona_a_compensacao(capsys):
    codigo = _bloco(
        'tentar { Int x = 1 / 0; } capturar (e) { escrever("tentar"); }\n'
        'escrever("segue");',
        'escrever("compensacao");',
    )
    linhas, _ = _saida(codigo, capsys)
    assert linhas == ["tentar", "segue"]


def test_erro_fora_do_tentar_ou_dentro_do_capturar_aciona_a_compensacao(capsys):
    fora = _bloco(
        'tentar { escrever("ok"); } capturar (e) { escrever("tentar"); }\n'
        "Int x = 1 / 0;",
        'escrever("compensacao");',
    )
    linhas, _ = _saida(fora, capsys)
    assert linhas == ["ok", "compensacao"]
    dentro = _bloco(
        'tentar { Int x = 1 / 0; } capturar (e) { escrever("tentar"); Int y = nada; }\n'
        'escrever("nao chega");',
        'escrever("compensacao");',
    )
    linhas, _ = _saida(dentro, capsys)
    assert linhas == ["tentar", "compensacao"]


def test_tentar_dentro_do_bloco_de_erro_da_compensacao(capsys):
    codigo = _bloco(
        "Int x = 1 / 0;",
        'tentar { Int y = nada; } capturar (e) { escrever("tratou", e.mensagem); }\n'
        'escrever("compensou");',
    )
    linhas, _ = _saida(codigo, capsys)
    assert linhas == ["tratou variavel 'nada' nao definida", "compensou"]


def test_sair_dentro_de_tentar_em_bloco_com_compensacao(capsys):
    codigo = _bloco(
        'tentar { sair(6); } capturar (e) { escrever("tentar"); }',
        'escrever("compensacao");',
    )
    linhas, interp = _saida(codigo, capsys)
    assert linhas == [] and interp.codigo_saida == 6


def test_a_gurumatrix_nao_muda_o_resultado(capsys):
    corpo = "tentar { Int x = nada; } capturar (e) { escrever(e.mensagem); }"
    solto, _ = _saida(corpo, capsys)
    em_bloco = (
        '[bloco]\n[sobrescrita]\n[nivel="ontologico"]\n[clave="ciencia"]\n'
        f"[/sobrescrita]\n¡codigo!\n{corpo}\n!/codigo!\n[/bloco]\n"
    )
    ast = parse(em_bloco)
    assert gm.validar(ast) == []
    Interpreter().interpretar(ast)
    assert capsys.readouterr().out.splitlines() == solto


# ---------------------------------------------------------------- sintaxe


def test_ast_do_tentar():
    no = parse("\n\ntentar { Int a = 1; }\ncapturar (falha) { escrever(falha); }")
    (tentar,) = no.elementos
    assert isinstance(tentar, Tentar)
    assert (tentar.lineno, tentar.variavel) == (3, "falha")
    assert len(tentar.corpo) == 1 and len(tentar.captura) == 1
    vazio = parse("tentar { } capturar (e) { }").elementos[0]
    assert vazio.corpo == [] and vazio.captura == []


def test_tentar_capturar_e_erro_continuam_validos_como_nomes(capsys):
    codigo = """
Int tentar = 1;
Int capturar = 2;
Int erro = 3;
funcao tentar(Int capturar) -> Int { retorna capturar * 2; }
tentar = tentar + capturar + erro;
escrever(tentar, tentar(5));
Object o = {"tentar": 1}; o.capturar = 2; escrever(o.tentar + o.capturar);
tentar { capturar = 1 / 0; } capturar (capturar) { escrever(tipo_de(capturar)); }
escrever(capturar);
"""
    linhas, _ = _saida(codigo, capsys)
    assert linhas == ["6 10", "3", "Object", "2"]


@pytest.mark.parametrize(
    "codigo, trecho",
    [
        ("tentar { }", "fim inesperado"),
        ("tentar { } escrever(1);", "token inesperado"),
        ("tentar { } capturar { }", "token inesperado '{'"),
        ("tentar { } capturar () { }", "token inesperado ')'"),
        ("tentar { } capturar (Int e) { }", "token inesperado"),
        ("tentar { } capturar (e);", "token inesperado ';'"),
        ("tentar escrever(1); capturar (e) { }", "token inesperado"),
        ("capturar (e) { }", "token inesperado"),
        ("tenta { } capturar (e) { }", "esperado: tentar { ... } capturar (erro)"),
        ("tentar { } captura (e) { }", "esperado: tentar { ... } capturar (erro)"),
        ("tentar { } capturar (e) { } capturar (f) { }", "token inesperado"),
    ],
)
def test_forma_errada_e_erro_de_sintaxe(codigo, trecho, capsys):
    ast, erros = parse_com_erros(codigo)
    capsys.readouterr()
    assert ast is None
    assert any(e["tipo"] == "sintatico" and trecho in e["mensagem"] for e in erros)


# ---------------------------------------------------------------- GVM, check e CLI


@pytest.mark.parametrize(
    "fonte, linha",
    [
        ("Int x = 1;\n\ntentar { x = 2; } capturar (e) { }", 3),
        ("funcao f() {\n    tentar { } capturar (e) { }\n}", 2),
        ("se (verdadeiro) {\n\n\n  tentar { } capturar (e) { }\n}", 4),
        (
            "[bloco]\n¡codigo!\ntentar { } capturar (e) { }\n!/codigo!\n[/bloco]\n",
            3,
        ),
    ],
)
def test_compilador_recusa_com_a_linha(fonte, linha):
    assert parse(fonte) is not None
    with pytest.raises(ErroDeCompilacao) as erro:
        compilar_fonte(fonte, "p.guru")
    assert str(erro.value) == (
        f"tentar/capturar nao e suportado pela maquina virtual v0.1 (linha {linha})"
    )
    assert (erro.value.linha, erro.value.arquivo) == (linha, "p.guru")


def test_cli_compilar_recusa_e_nao_grava(tmp_path):
    fonte = tmp_path / "p.guru"
    fonte.write_text("Int x = 1;\ntentar { x = 2; } capturar (e) { }\n", "utf-8")
    r = _cli("compilar", fonte)
    assert r.returncode == 1
    assert (
        "tentar/capturar nao e suportado pela maquina virtual v0.1 (linha 2)"
        in r.stdout
    )
    assert "nada foi gravado" in r.stdout
    assert not (tmp_path / "p.gurub").exists()
    assert "Traceback" not in r.stdout + r.stderr


def test_cli_run_sai_com_0_se_capturou_e_com_1_se_o_capturar_falhou(tmp_path):
    bom = tmp_path / "bom.guru"
    bom.write_text(
        'tentar {\n    Int x = 1 / 0;\n} capturar (e) {\n    escrever("ok");\n}\n',
        "utf-8",
    )
    r = _cli("run", bom)
    assert (r.returncode, r.stdout, r.stderr) == (0, "ok\n", "")
    ruim = tmp_path / "ruim.guru"
    ruim.write_text(
        "tentar {\n    Int x = 1 / 0;\n} capturar (e) {\n    Int y = nada;\n}\n",
        "utf-8",
    )
    r = _cli("run", ruim)
    assert r.returncode == 1
    assert "GuruDevError: variavel 'nada' nao definida" in r.stdout
    assert f"em {ruim}, linha 4" in r.stdout
    assert "Traceback" not in r.stdout + r.stderr


def test_importar_dentro_de_tentar_e_recusado_no_check_e_na_execucao(tmp_path):
    (tmp_path / "m.guru").write_text("Int x = 1;\n", encoding="utf-8")
    prog = tmp_path / "p.guru"
    prog.write_text(
        'tentar {\n    importar "m.guru" como m;\n} capturar (e) {\n'
        "    escrever(e.mensagem);\n}\n",
        encoding="utf-8",
    )
    resultado = verificar_arquivo(str(prog))
    assert [p.linha for p in resultado.problemas] == [2]
    assert "importar so pode aparecer no nivel do arquivo" in (
        resultado.problemas[0].texto()
    )
    r = _cli("run", prog)
    # na execucao e um erro da linguagem como outro qualquer: o capturar o ve
    assert r.returncode == 0
    assert "importar so pode aparecer no nivel do arquivo" in r.stdout
