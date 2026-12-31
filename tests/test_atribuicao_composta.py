"""Atribuicao composta: +=, -=, *= e /= (LING-09).

`alvo op= valor` equivale a `alvo = alvo op valor`, com o alvo avaliado uma
so vez. Vale para variavel, item de lista, chave de objeto e atributo. O
interpretador e o gabarito; a GVM tem de dar o mesmo resultado.
"""

import contextlib
import io

import pytest

from gurudev import GVM, GuruDevError, Interpreter, Permissoes, compilar_fonte
from gurudev.ast_nodes import AcessoIndice, AcessoPropriedade, AtribuicaoComposta
from gurudev.compilador import ErroDeCompilacao
from gurudev.gurub import desserializar, serializar
from gurudev.lexer.gurudev_lexer import tokenize
from gurudev.parser import parse, parse_com_erros


def _na_gvm(fonte):
    """Caminho completo: compilar, gravar em bytes, carregar e executar."""
    programa = desserializar(serializar(compilar_fonte(fonte, "p.guru")))
    return GVM().executar(programa)


def _no_interpretador(fonte):
    interp = Interpreter()
    interp.definir_arquivo_principal("p.guru")
    return interp.interpretar(parse(fonte))


def _saida(funcao):
    """(saida, erro, linha) de uma execucao."""
    texto = io.StringIO()
    try:
        with contextlib.redirect_stdout(texto):
            funcao()
    except GuruDevError as erro:
        return texto.getvalue(), str(erro), erro.linha
    return texto.getvalue(), None, None


def _nos_dois(fonte):
    """Resultado na GVM, conferido contra o interpretador."""
    assert parse(fonte) is not None, fonte
    gabarito = _saida(lambda: _no_interpretador(fonte))
    assert _saida(lambda: _na_gvm(fonte)) == gabarito
    return gabarito


# ---------------------------------------------------------------- uso correto

CASOS_VALIDOS = {
    "variavel": (
        "Int x = 1; x += 2; x *= 3; x -= 1; escrever(x);"
        " Float f = 9; f /= 2; escrever(f);",
        "8\n4.5\n",
    ),
    "sem_espacos_e_valor_negativo": (
        "Int x=1;x+=2;x-=-3;x*=2; Int y = 5; y =-1; escrever(x, y, x -1);",
        "12 -1 11\n",
    ),
    "texto": ('String s = "a"; s += "b"; s += 1; s += nulo; escrever(s);', "ab1nulo\n"),
    "lado_direito_e_expressao_inteira": (
        "Int x = 10; x -= 2 + 3; x *= 1 + 1; escrever(x);",
        "10\n",
    ),
    "item_de_lista": (
        "Array a = [1, 2, 3]; a[0] += 10; a[1] -= 1; a[2] *= 4; a[0] /= 2;"
        " escrever(a);",
        "[5.5, 1, 12]\n",
    ),
    "lista_de_listas": (
        "Array m = [[1, 2], [3, 4]]; m[1][0] += 10; escrever(m);",
        "[[1, 2], [13, 4]]\n",
    ),
    "chave_de_objeto": (
        'Object o = {"n": 1, "t": "x"}; o["n"] += 4; o["t"] += "y"; escrever(o);',
        "{'n': 5, 't': 'xy'}\n",
    ),
    "atributo_de_objeto": (
        'Object o = {"n": 1}; o.n += 1; o.n *= 5; o.n -= 3; o.n /= 2; escrever(o);',
        "{'n': 3.5}\n",
    ),
    "caminho_misto": (
        'Object o = {"l": [1], "p": {"q": 2}}; o.l[0] *= 7; o.p.q -= 1;'
        ' o["p"].q += 5; escrever(o);',
        "{'l': [7], 'p': {'q': 6}}\n",
    ),
    "incremento_do_para": (
        "para (Int i = 0; i < 10; i += 3) { escrever(i); }"
        " Int j = 10; enquanto (j > 0) { j -= 4; } escrever(j);",
        "0\n3\n6\n9\n-2\n",
    ),
    "dentro_de_funcao_e_recursao": (
        "funcao soma(Int n, Array acc) { se (n == 0) { retorna acc; }"
        " acc[0] += n; retorna soma(n - 1, acc); } escrever(soma(10, [0]));",
        "[55]\n",
    ),
    "dentro_de_laco_com_break_e_continue": (
        "Int i = 0; enquanto (verdadeiro) { Array a = [i]; a[0] += 1; i += 1;"
        " se (i > 3) { break; } continue; } escrever(i);"
        " Array b = [[1]]; para (Array c : b) { c[0] += 1; se (c[0] > 1)"
        " { quebra; } } escrever(b);",
        "4\n[[2]]\n",
    ),
    "em_bloco": (
        "[bloco]\n¡codigo!\nInt x = 1;\nx += 1;\nArray a = [1];\na[0] *= 5;\n"
        "escrever(x, a);\n!/codigo!\n[/bloco]\n",
        "2 [5]\n",
    ),
    "lista_mais_lista_cria_lista_nova": (
        "Array a = [1]; Array b = a; a += [2]; escrever(a, b);",
        "[1, 2] [1]\n",
    ),
    "objeto_sem_a_chave_le_nulo_pelo_ponto": (
        'Object o = {}; o.x += "a"; escrever(o);',
        "{'x': 'nuloa'}\n",
    ),
    "comentarios_nao_se_confundem": (
        "Float x = 8; x /= 2; // x /= 0\n/* x *= 0; */ x *= 3; escrever(x);",
        "12\n",
    ),
}


@pytest.mark.parametrize("fonte, esperado", CASOS_VALIDOS.values(), ids=CASOS_VALIDOS)
def test_uso_correto_no_interpretador_e_na_gvm(fonte, esperado):
    assert _nos_dois(fonte) == (esperado, None, None)


@pytest.mark.parametrize(
    "composta, extensa",
    [
        ("Int x = 5; x += 2; escrever(x);", "Int x = 5; x = x + 2; escrever(x);"),
        ("Int x = 5; x -= 2 * 3;", "Int x = 5; x = x - 2 * 3;"),
        ("Float x = 5; x *= 2; x /= 4;", "Float x = 5; x = x * 2; x = x / 4;"),
        (
            "para (Int i = 0; i < 3; i += 1) { }",
            "para (Int i = 0; i < 3; i = i + 1) { }",
        ),
    ],
)
def test_em_variavel_e_a_mesma_arvore_e_o_mesmo_gurub_da_forma_extensa(
    composta, extensa
):
    assert parse(composta) == parse(extensa)
    assert serializar(compilar_fonte(composta, "p.guru")) == serializar(
        compilar_fonte(extensa, "p.guru")
    )


def test_ast_de_item_e_de_atributo():
    item, atributo, caminho = parse("a[0] += 1;\n\no.n -= 2;\ng().n *= 3;").elementos
    assert isinstance(item, AtribuicaoComposta)
    assert isinstance(item.alvo, AcessoIndice)
    assert (item.operador, item.lineno) == ("+", 1)
    assert isinstance(atributo.alvo, AcessoPropriedade)
    assert (atributo.operador, atributo.lineno) == ("-", 3)
    assert (atributo.alvo.objeto, atributo.alvo.propriedade) == ("o", "n")
    assert isinstance(caminho.alvo, AcessoPropriedade)
    assert (caminho.operador, caminho.lineno) == ("*", 4)


def test_tokens():
    tipos = [(t.type, t.value) for t in tokenize("x += 1 -= 2 *= 3 /= 4 = - + * /")]
    assert tipos[1] == ("COMPOUND_ASSIGN", "+=")
    assert [v for t, v in tipos if t == "COMPOUND_ASSIGN"] == ["+=", "-=", "*=", "/="]
    assert [t for t, _ in tipos[-5:]] == [
        "ASSIGN",
        "MINUS",
        "PLUS",
        "MULTIPLY",
        "DIVIDE",
    ]


# ---------------------------------------------------------------- avaliacao unica

UMA_VEZ = {
    "indice_de_lista": (
        'funcao f() { escrever("f"); retorna 1; }\n'
        "Array a = [1, 2, 3];\na[f()] += 1;\nescrever(a);",
        "f\n[1, 3, 3]\n",
    ),
    "chave_de_objeto": (
        'funcao k() { escrever("k"); retorna "n"; }\n'
        'Object o = {"n": 1};\no[k()] += 1;\nescrever(o);',
        "k\n{'n': 2}\n",
    ),
    "objeto_do_atributo": (
        'Object o = {"n": 1};\nfuncao g() { escrever("g"); retorna o; }\n'
        "g().n += 1;\nescrever(o);",
        "g\n{'n': 2}\n",
    ),
    "alvo_e_indice": (
        'Array a = [1, 2];\nfuncao g() { escrever("g"); retorna a; }\n'
        'funcao f() { escrever("f"); retorna 0; }\n'
        "g()[f()] *= 10;\nescrever(a);",
        "g\nf\n[10, 2]\n",
    ),
    "contador_de_chamadas": (
        "Int chamadas = 0;\nArray a = [0, 0];\n"
        "funcao f() { chamadas += 1; retorna chamadas - 1; }\n"
        "a[f()] += 5;\na[f()] -= 5;\nescrever(a, chamadas);",
        "[5, -5] 2\n",
    ),
}


@pytest.mark.parametrize("fonte, esperado", UMA_VEZ.values(), ids=UMA_VEZ)
def test_alvo_e_avaliado_uma_so_vez(fonte, esperado):
    assert _nos_dois(fonte) == (esperado, None, None)


def test_ordem_alvo_indice_valor_atual_e_lado_direito():
    fonte = (
        "funcao lado(String s) { escrever(s); retorna [0, 1, 2]; }\n"
        'lado("alvo")[lado("indice")[1]] += lado("valor")[2];\n'
    )
    assert _nos_dois(fonte) == ("alvo\nindice\nvalor\n", None, None)
    # O lado direito roda depois de o alvo, o indice e o valor atual estarem
    # lidos: trocar a variavel no meio nao muda onde a conta e gravada.
    fonte = (
        "Array a = [1, 2]; Int i = 0; Array b = a;\n"
        "funcao troca() { i = 1; a = [7, 8]; b[0] = 50; retorna 100; }\n"
        "a[i] += troca();\nescrever(a, b, i);\n"
        "Int x = 1; funcao muda() { x = 50; retorna 1; } x += muda(); escrever(x);\n"
    )
    assert _nos_dois(fonte) == ("[7, 8] [101, 2] 1\n2\n", None, None)


def test_gvm_usa_so_instrucoes_existentes_e_temporarios_invisiveis():
    fonte = 'Array a = [1]; a[0] += 1; Object o = {"n": 1}; o.n += 1; escrever(a, o);'
    programa = compilar_fonte(fonte, "p.guru")
    texto = serializar(programa).decode("utf-8")
    assert 'str "@alvo"' in texto and 'str "@indice"' in texto
    with contextlib.redirect_stdout(io.StringIO()):
        maquina = GVM().executar(desserializar(serializar(programa)))
    # o escopo dos temporarios e fechado na propria oracao
    assert sorted(maquina.env.vars) == ["a", "o"]
    # o programa nao consegue escrever esses nomes
    for nome in ("@alvo", "@indice"):
        ast, erros = parse_com_erros(f"escrever({nome});")
        assert ast is None and erros[0]["tipo"] == "lexico"
    # nem os ve por reflexao: nenhuma variavel do programa se chama assim
    with contextlib.redirect_stdout(io.StringIO()):
        interp = _no_interpretador(fonte)
    assert sorted(interp.env.vars) == ["a", "o"]


# ---------------------------------------------------------------- erros

ERROS = [
    (
        "Int x = 3;\nx /= 2;",
        "tipo incompativel: variavel 'x' e Int, recebeu Float",
        2,
    ),
    (
        'Int x = 3;\nx += "a";',
        "tipo incompativel: variavel 'x' e Int, recebeu String",
        2,
    ),
    ("Int x = 3;\n\nx /= 0;", "divisao por zero (linha 3)", 3),
    ("y += 1;", "variavel 'y' nao definida", 1),
    ("\ny[0] += 1;", "variavel 'y' nao definida", 2),
    ("y.z += 1;", "variavel 'y' nao definida", 1),
    ("pi += 1;", "variavel 'pi' nao declarada", 1),
    ("constante Int c = 1;\nc += 1;", "'c' e constante e nao pode mudar", 2),
    (
        "constante Array a = [1];\na[0] += 1;",
        "'a' e constante e nao pode mudar (linha 2)",
        2,
    ),
    (
        'constante Object o = {"n": [1]};\no.n[0] += 1;',
        "'o' e constante e nao pode mudar (linha 2)",
        2,
    ),
    (
        'constante Object o = {"n": 1};\n\no.n += 1;',
        "'o' e constante e nao pode mudar (linha 3)",
        3,
    ),
    (
        "Array a = [1];\na[3] += 1;",
        "indice 3 fora dos limites: Array de tamanho 1 (linha 2)",
        2,
    ),
    (
        'Array a = [1];\na["x"] += 1;',
        "indice de Array deve ser Int, recebeu String (linha 2)",
        2,
    ),
    ('String s = "ab";\ns[0] += "c";', "String nao pode ser alterada por indice", 2),
    ('Object o = {};\no["x"] += 1;', "chave 'x' nao existe no objeto (linha 2)", 2),
    ("Object o = {};\no[0] += 1;", "chave de objeto deve ser String, recebeu Int", 2),
    (
        "Object o = {};\no.x += 1;",
        "operador '+' nao suportado para Void e Int (linha 2)",
        2,
    ),
    (
        'Object o = {"x": 1};\no._y += 1;',
        "acesso a '_y' nao permitido: nomes iniciados por '_' sao internos",
        2,
    ),
    ("Int n = 1;\nn[0] += 1;", "Int nao aceita acesso por indice (linha 2)", 2),
    (
        "Int n = 1;\nn.x += 1;",
        "operador '+' nao suportado para Void e Int (linha 2)",
        2,
    ),
    ('String s = "a";\ns.x += "b";', "nao e possivel atribuir 'x' em 's'", 2),
    (
        "Array a = [1, 2];\na[0] -= verdadeiro;",
        "operador '-' nao suportado para Int e Bool (linha 2)",
        2,
    ),
    ("Array a = [1, 2];\na[1] /= 0;", "divisao por zero (linha 2)", 2),
    (
        'Array a = [1];\nfuncao f() { escrever("f"); retorna 9; }\na[f()] += 1;',
        "indice 9 fora dos limites: Array de tamanho 1 (linha 3)",
        3,
    ),
]


@pytest.mark.parametrize("fonte, mensagem, linha", ERROS)
def test_erro_igual_no_interpretador_e_na_gvm(fonte, mensagem, linha):
    _, erro, onde = _nos_dois(fonte)
    assert erro is not None and mensagem in erro
    assert onde == linha


def test_erro_acontece_antes_de_avaliar_o_lado_direito_quando_o_alvo_e_invalido():
    fonte = (
        'funcao v() { escrever("valor"); retorna 1; }\n' "Array a = [1];\na[5] += v();"
    )
    saida, erro, _ = _nos_dois(fonte)
    assert saida == "" and "fora dos limites" in erro
    fonte = (
        'funcao v() { escrever("valor"); retorna 1; }\n'
        "constante Array a = [1];\na[0] += v();"
    )
    saida, erro, _ = _nos_dois(fonte)
    assert saida == "" and "'a' e constante" in erro


@pytest.mark.parametrize(
    "codigo",
    [
        "Int x = 1; x %= 2;",
        "Int x = 1; x++;",
        "Int x = 1; x += ;",
        "Int x = 1; x + = 2;",
        "Int x += 1;",
        "Int x = 1; ACU.x += 1;",
        "Int x = 1; Int y = x += 1;",
        "Int x = 1; x += 1 += 2;",
        "Array a = [1]; a[0] += 1 += 2;",
        "Array a = [1]; para (Int i = 0; i < 1; a[0] += 1) { }",
        "funcao f() { retorna 1; } f() += 1;",
        "escrever(x += 1);",
    ],
)
def test_forma_que_nao_existe_e_erro_de_sintaxe(codigo, capsys):
    ast, erros = parse_com_erros(codigo)
    capsys.readouterr()
    assert ast is None and erros


# ---------------------------------------------------------------- classes e modulos

CONTA = """
classe Conta {
    Int saldo = 10;
    Float taxa = 1;
    Array extrato;
    funcao iniciar() { this.extrato = [0]; }
    funcao depositar(Int v) { this.saldo += v; this.extrato[0] += v; }
    funcao eu() { escrever("eu"); retorna this; }
}
Conta c = Conta();
"""


def _classe(codigo, capsys):
    Interpreter().interpretar(parse(CONTA + codigo))
    return capsys.readouterr().out


def test_atributo_de_instancia_por_fora_por_this_e_por_caminho(capsys):
    saida = _classe(
        "c.depositar(5); c.saldo -= 3; c.taxa /= 4; c.taxa *= 2; c.extrato[0] *= 2;"
        " c.eu().saldo += 100; Array cs = [c]; cs[0].saldo += 1000;"
        " escrever(c.saldo, c.taxa, c.extrato);",
        capsys,
    )
    assert saida == "eu\n1112 0.5 [10]\n"


@pytest.mark.parametrize(
    "codigo, mensagem",
    [
        ("c.saldo /= 2;", "tipo incompativel: Conta.saldo e Int, recebeu Float"),
        ('c.saldo += "x";', "tipo incompativel: Conta.saldo e Int, recebeu String"),
        ("c.nada += 1;", "atributo 'nada' nao existe em 'Conta'"),
        ("c._x += 1;", "acesso a '_x' nao permitido"),
        ("c.eu().nada += 1;", "atributo 'nada' nao existe em 'Conta'"),
        ("constante Conta k = c; k.saldo += 1;", "'k' e constante e nao pode mudar"),
        ("constante Conta k = c; k.extrato[0] += 1;", "'k' e constante"),
        ("Conta.__metodos__ += 1;", "nao permitido"),
        ("super.saldo += 1;", "'super' so chama metodos"),
    ],
)
def test_atributo_de_instancia_segue_as_regras_da_leitura_e_da_gravacao(
    codigo, mensagem, capsys
):
    with pytest.raises(GuruDevError, match=mensagem) as erro:
        _classe(codigo, capsys)
    assert erro.value.linha == 11
    assert Interpreter().interpretar(parse(CONTA)).env.get("c").atributos["saldo"] == 10


def test_tipo_do_atributo_e_conferido_sem_alterar_o_valor(capsys):
    interp = Interpreter()
    interp.interpretar(parse(CONTA))
    with pytest.raises(GuruDevError, match="Conta.saldo e Int, recebeu Float"):
        interp.interpretar(parse("c.saldo /= 4;"))
    assert interp.env.get("c").atributos["saldo"] == 10


@pytest.mark.parametrize(
    "oracao",
    ["m.contador += 5;", "m.lista[0] += 9;", "m.cfg.a *= 2;", 'm.cfg["a"] -= 2;'],
)
def test_nomes_de_modulo_nao_sao_alterados_de_fora(tmp_path, oracao, capsys):
    (tmp_path / "m.guru").write_text(
        'Int contador = 1;\nArray lista = [1, 2];\nObject cfg = {"a": 1};\n'
        "funcao mais() { contador += 1; retorna contador; }\n",
        encoding="utf-8",
    )
    prog = tmp_path / "p.guru"
    prog.write_text(
        f'importar "m.guru" como m;\n{oracao}\nescrever(m.contador);\n',
        encoding="utf-8",
    )
    with pytest.raises(GuruDevError) as erro:
        Interpreter(permissoes=Permissoes.todas()).executar_arquivo(str(prog))
    assert "'m' e constante e nao pode mudar" in str(erro.value)
    assert erro.value.linha == 2
    # o modulo altera as proprias variaveis normalmente
    prog.write_text(
        'importar "m.guru" como m;\nescrever(m.mais(), m.contador);\n', encoding="utf-8"
    )
    Interpreter(permissoes=Permissoes.todas()).executar_arquivo(str(prog))
    assert capsys.readouterr().out == "2 2\n"


def test_classe_continua_recusada_pela_gvm_e_composta_sozinha_nao():
    with pytest.raises(ErroDeCompilacao, match="classe nao e suportado"):
        compilar_fonte(CONTA + "c.saldo += 1;", "p.guru")
    with pytest.raises(ErroDeCompilacao, match=r"super nao e suportado .*\(linha 2\)"):
        compilar_fonte("Int x = 1;\nsuper.saldo += 1;", "p.guru")
    assert compilar_fonte('Object o = {"n": 1}; o.n += 1;', "p.guru")


# ---------------------------------------------------------------- outros lugares


def test_dentro_da_compensacao(capsys):
    codigo = (
        "Int x = 1;\nArray a = [1];\n"
        "$$bloco$$\n¡codigo!\nx += 1;\nInt z = 1 / 0;\n!/codigo!\n"
        "$$compensacao$$\n$$erro]\nx *= 10;\na[0] -= 5;\n$$/erro$$\n$$/compensacao$$\n"
        "$$/bloco$$\nescrever(x, a);\n"
    )
    Interpreter().interpretar(parse(codigo))
    assert capsys.readouterr().out == "20 [-4]\n"


def test_acu_e_constante_continuam_com_o_mesmo_papel(capsys):
    codigo = "ACU.Int x = 1; x += 1; ACU.x = x + 1; x *= 2; escrever(x);"
    assert _nos_dois(codigo) == ("6\n", None, None)
    with pytest.raises(GuruDevError, match="'k' e constante e nao pode mudar"):
        Interpreter().interpretar(parse("constante Int k = 1; k += 1;"))
