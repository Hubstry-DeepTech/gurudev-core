"""Decisoes do autor 10 a 16: argumentos, caminhos, sair, modulos, saida e tempo."""

import os
import subprocess
import sys

import pytest

from gurudev import GuruDevError, Permissoes, interpretar
from gurudev import gurumatrix as gm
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


def _bloco(atributos, codigo="Int x = 1;"):
    return (
        f"[bloco]\n[sobrescrita]\n{atributos}\n[/sobrescrita]\n"
        f"¡codigo!\n{codigo}\n!/codigo!\n[/bloco]\n"
    )


# ------------------------------------------------- 10: args()


def test_args_sem_argumentos_e_lista_vazia(capsys):
    interpretar("escrever(args());")
    assert capsys.readouterr().out == "[]\n"


def test_args_converte_para_string_no_uso_embutido(capsys):
    interpretar(
        'para (String a : args()) { escrever(tipo_de(a) + ":" + a); }',
        argumentos=[1, 2.5, "x"],
    )
    assert capsys.readouterr().out == "String:1\nString:2.5\nString:x\n"


def test_args_nao_aceita_argumento(capsys):
    with pytest.raises(GuruDevError, match="args.. espera 0 argumento"):
        interpretar("escrever(args(1));")


# ------------------------------------------------- 11: caminhos


def test_caminhos_de_dados_sao_relativos_a_pasta_do_comando(tmp_path):
    projeto = tmp_path / "projeto"
    projeto.mkdir()
    (projeto / "util.guru").write_text(
        'funcao nome() -> String { retorna "dado.txt"; }\n', encoding="utf-8"
    )
    (projeto / "dado.txt").write_text("da pasta do programa", encoding="utf-8")
    (projeto / "p.guru").write_text(
        'importar "util.guru" como util;\n'  # relativo ao arquivo .guru
        "escrever(arquivo_existe(util.nome()));\n"
        'escrever_arquivo("saida.txt", "a");\n'
        'anexar_arquivo("saida.txt", "b");\n'
        'escrever(ler_arquivo("saida.txt"));\n',
        encoding="utf-8",
    )
    trabalho = tmp_path / "trabalho"
    trabalho.mkdir()
    r = _cli("run", str(projeto / "p.guru"), cwd=str(trabalho))
    assert (r.returncode, r.stdout) == (0, "falso\nab\n"), r.stdout + r.stderr
    assert (trabalho / "saida.txt").read_text(encoding="utf-8") == "ab"
    assert not (projeto / "saida.txt").exists()


def test_arquivo_existe_devolve_falso_para_pasta(tmp_path, capsys):
    (tmp_path / "pasta").mkdir()
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    pasta = str(tmp_path / "pasta").replace("\\", "/")
    arquivo = str(tmp_path / "a.txt").replace("\\", "/")
    interpretar(
        f'escrever(arquivo_existe("{pasta}"));'
        f'escrever(arquivo_existe("{arquivo}"));'
        f'escrever(arquivo_existe("{pasta}/nao_ha.txt"));',
        permissoes=Permissoes.todas(),
    )
    assert capsys.readouterr().out == "falso\nverdadeiro\nfalso\n"


def test_ler_pasta_e_erro_da_linguagem(tmp_path):
    pasta = str(tmp_path).replace("\\", "/")
    with pytest.raises(GuruDevError, match="ler_arquivo"):
        interpretar(f'ler_arquivo("{pasta}");', permissoes=Permissoes.todas())


# ------------------------------------------------- 12: sair()


@pytest.mark.parametrize(
    "chamada, trecho",
    [
        ("sair(verdadeiro);", "espera Int no argumento 1, recebeu Bool"),
        ('sair("1");', "espera Int no argumento 1, recebeu String"),
        ("sair(1.0);", "espera Int no argumento 1, recebeu Float"),
        ("sair(nulo);", "espera Int no argumento 1"),
        ("sair(256);", "entre 0 e 255"),
        ("sair(0 - 1);", "entre 0 e 255"),
        ("sair();", "espera 1 argumento"),
    ],
)
def test_sair_exige_int_de_0_a_255(chamada, trecho):
    with pytest.raises(GuruDevError) as erro:
        interpretar(chamada)
    assert trecho in str(erro.value)


@pytest.mark.parametrize("codigo", [0, 1, 255])
def test_sair_aceita_os_limites(codigo):
    assert interpretar(f"sair({codigo});").codigo_saida == codigo


def test_sair_encerra_na_hora_dentro_de_funcao_e_laco(capsys):
    interp = interpretar(
        "funcao f(Int n) { enquanto (verdadeiro) { se (n > 2) { sair(7); } "
        'escrever(n); n = n + 1; } }\nf(1);\nescrever("depois");'
    )
    assert interp.codigo_saida == 7
    assert capsys.readouterr().out == "1\n2\n"


def test_sair_nao_e_capturado_por_compensacao(capsys):
    codigo = (
        "$$bloco$$\n"
        '¡codigo!\nescrever("antes");\nsair(3);\nescrever("nao");\n!/codigo!\n'
        "$$compensacao$$\n$$erro]\n"
        'escrever("compensou");\n'
        "$$/erro$$\n$$/compensacao$$\n$$/bloco$$\n"
        'escrever("fim");\n'
    )
    ast = parse(codigo)
    assert ast is not None
    interp = Interpreter()
    interp.interpretar(ast)
    assert interp.codigo_saida == 3
    assert capsys.readouterr().out == "antes\n"


def test_erro_comum_e_capturado_pela_mesma_compensacao(capsys):
    # contraprova: a compensacao do teste acima realmente captura erros
    codigo = (
        "$$bloco$$\n"
        '¡codigo!\nescrever("antes");\nescrever(1 / 0);\n!/codigo!\n'
        "$$compensacao$$\n$$erro]\n"
        'escrever("compensou");\n'
        "$$/erro$$\n$$/compensacao$$\n$$/bloco$$\n"
    )
    ast = parse(codigo)
    assert ast is not None
    Interpreter().interpretar(ast)
    assert capsys.readouterr().out == "antes\ncompensou\n"


# ------------------------------------------------- 13: importar


@pytest.fixture
def modulo(tmp_path):
    (tmp_path / "m.guru").write_text(
        'Int contador = 1;\nArray lista = [1, 2];\nObject cfg = {"a": 1};\n'
        "funcao soma(Int a) -> Int { contador = contador + a; retorna contador; }\n",
        encoding="utf-8",
    )
    return tmp_path


def _rodar_com_modulo(pasta, corpo):
    prog = pasta / "p.guru"
    prog.write_text(f'importar "m.guru" como m;\n{corpo}\n', encoding="utf-8")
    interp = Interpreter(permissoes=Permissoes.todas())
    return interp.executar_arquivo(str(prog))


def test_nomes_do_modulo_podem_ser_lidos(modulo, capsys):
    _rodar_com_modulo(
        modulo, "escrever(m.contador); escrever(m.lista); escrever(m.soma(2));"
    )
    assert capsys.readouterr().out == "1\n[1, 2]\n3\n"


@pytest.mark.parametrize(
    "oracao",
    [
        "m.contador = 5;",
        "m.novo = 1;",
        "m.lista[0] = 9;",
        "m.lista.adicionar(3);",
        "m.cfg.a = 2;",
        'm.cfg["a"] = 2;',
        'm.cfg.remover("a");',
        "m = 3;",
    ],
)
def test_nomes_do_modulo_nao_sao_alterados_de_fora(modulo, oracao, capsys):
    with pytest.raises(GuruDevError) as erro:
        _rodar_com_modulo(modulo, oracao + " escrever(m.contador);")
    assert "'m' e constante e nao pode mudar" in str(erro.value)
    assert erro.value.linha == 2
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "corpo",
    [
        'se (verdadeiro) { importar "m.guru" como n; }',
        'funcao f() { importar "m.guru" como n; }\nf();',
        'enquanto (verdadeiro) { importar "m.guru" como n; }',
    ],
)
def test_importar_so_vale_no_nivel_superior(modulo, corpo):
    with pytest.raises(GuruDevError, match="importar so pode aparecer no nivel"):
        _rodar_com_modulo(modulo, corpo)


def test_check_recusa_importar_fora_do_nivel_superior_mesmo_sem_chamar(tmp_path):
    (tmp_path / "m.guru").write_text("Int x = 1;\n", encoding="utf-8")
    prog = tmp_path / "p.guru"
    prog.write_text('funcao f() {\n  importar "m.guru" como m;\n}\n', encoding="utf-8")
    r = _cli("check", str(prog))
    assert r.returncode == 1
    assert "p.guru:2: erro: importar so pode aparecer no nivel do arquivo" in r.stdout


# ------------------------------------------------- 14: saida do programa


def test_saida_do_run_tem_so_o_que_o_programa_escreveu(tmp_path):
    prog = tmp_path / "p.guru"
    prog.write_text(
        _bloco('[nivel="ontologico"]\n[clave="ciencia"]', 'escrever("oi");'),
        encoding="utf-8",
    )
    r = _cli("run", str(prog))
    assert (r.returncode, r.stdout, r.stderr) == (0, "oi\n", "")

    r = _cli("run", "--significancia", str(prog))
    assert r.returncode == 0
    assert r.stdout.startswith("oi\n")
    assert "Quantum Results" in r.stdout
    assert "nao medem significado" in r.stdout


def test_exemplo_ontologico_roda_sem_apendice():
    exemplo = os.path.join(RAIZ, "examples", "ontologico.guru")
    r = _cli("run", exemplo)
    assert r.returncode == 0 and r.stderr == ""
    assert "Quantum Results" not in r.stdout
    assert r.stdout.rstrip().endswith("=== Motor Ontologico Ativo ===")


# ------------------------------------------------- 15: "basico" nao e nivel


def test_basico_nao_e_nivel_valido():
    with pytest.raises(gm.ErroDeEixo, match="fora do eixo k"):
        gm.indice_de("k", "basico")
    for caminho in (
        os.path.join(RAIZ, "examples", "ontologico.guru"),
        os.path.join(
            RAIZ, "tests", "fuzz_regressoes", "conformidade", "4a23a461057da314.guru"
        ),
    ):
        with open(caminho, encoding="utf-8") as f:
            fonte = f.read()
        assert 'nivel="basico"' not in fonte and 'nivel="literal"' in fonte
        assert gm.validar(parse(fonte), caminho) == []


# ------------------------------------------------- 16: tempo e equivalencias


def test_os_cinco_tempos_na_ordem_do_autor():
    assert gm.EIXO_T == (
        "compilacao",
        "interpretacao",
        "execucao_linear",
        "execucao_paralela",
        "visualizacao",
    )
    assert [gm.indice_de("t", t) for t in gm.EIXO_T] == [1, 2, 3, 4, 5]
    # como GURU_MATRIX5D.md escreve o quinto tempo
    assert gm.indice_de("t", "Visualização/Educação") == 5


@pytest.mark.parametrize("tempo, indice", list(zip(gm.EIXO_T, range(1, 6))))
def test_tempo_declarado_na_sobrescrita(tempo, indice):
    ast = parse(_bloco(f'[tempo="{tempo}"]'))
    assert ast is not None
    entrada = gm.classificar(ast)[0].entradas()[0]
    assert entrada.coordenada.t == tempo
    assert entrada.coordenada.indices()[3] == indice


def test_tempo_na_forma_com_cifroes_e_na_forma_com_colchetes():
    cifroes = (
        '$$bloco$$\n$$sobrescrita$$\n$$tempo="execucao_paralela"$$\n'
        "$$/sobrescrita$$\n¡codigo!\nInt x = 1;\n!/codigo!\n$$/bloco$$\n"
    )
    for fonte in (cifroes, _bloco('[tempo="execucao_paralela"]')):
        ast = parse(fonte)
        assert ast is not None
        entrada = gm.classificar(ast)[0].entradas()[0]
        assert entrada.coordenada.t == "execucao_paralela"
        assert entrada.coordenada.indices() == (None, None, None, 4, None)


def test_tempo_sem_declaracao_fica_ausente():
    ast = parse(_bloco('[clave="arte"]'))
    entrada = gm.classificar(ast)[0].entradas()[0]
    assert entrada.coordenada.t is None
    assert entrada.coordenada.indices() == (None, 1, None, None, None)


def test_tempo_fora_do_eixo_e_erro_com_linha():
    ast = parse(_bloco('[tempo="ontem"]'))
    (problema,) = gm.validar(ast, "p.guru")
    assert 'tempo="ontem" esta fora do eixo t' in str(problema)
    assert "(linha 3)" in str(problema)


@pytest.mark.parametrize(
    "eixo, escrito, canonico",
    [
        ("i", "SUBSTÂNCIA", "substancia"),
        ("i", "Relação", "relacao"),
        ("i", "AÇÃO", "acao"),
        ("j", "Ciência", "ciencia"),
        ("j", "FILOSOFIA", "filosofia"),
        ("j", "Tradição Espiritual", "tradicao_espiritual"),
        ("j", "ESPIRITUAL", "tradicao_espiritual"),
        ("k", "ONTOLÓGICO", "ontologico"),
        ("k", "Místico", "mistico"),
        ("t", "Compilação", "compilacao"),
        ("t", "EXECUÇÃO LINEAR", "execucao_linear"),
        ("t", "Visualização", "visualizacao"),
        ("l", "FUNCIONAL", "funcional"),
        ("l", "Orientado a Objetos", "orientado_a_objetos"),
    ],
)
def test_acentos_e_maiusculas_sao_equivalentes_em_todos_os_eixos(
    eixo, escrito, canonico
):
    assert gm.canonico(eixo, escrito) == canonico
    assert gm.indice_de(eixo, escrito) == gm.indice_de(eixo, canonico)


def test_equivalencia_vale_na_sobrescrita():
    a = parse(_bloco('[nivel="ONTOLÓGICO"]\n[clave="Ciência"]\n[tempo="Compilação"]'))
    b = parse(_bloco('[nivel="ontologico"]\n[clave="ciencia"]\n[tempo="compilacao"]'))
    ea = gm.classificar(a)[0].entradas()[0]
    eb = gm.classificar(b)[0].entradas()[0]
    assert ea.coordenada == eb.coordenada
    assert ea.coordenada.indices() == (None, 2, 7, 1, None)


# ------------------------------------------------- 17: "linha N" nos erros


@pytest.mark.parametrize(
    "fonte, mensagem, linha",
    [
        ('escrever("a");\nbreak;', "break fora de laco", 2),
        ('escrever("a");\n\ncontinue;', "continue fora de laco", 3),
        ('escrever("a");\nretorna 2;', "return fora de funcao", 2),
        ("funcao f() {\n    quebra;\n}\n\nf();", "break fora de laco", 2),
        (
            "Int fora = 5;\nfuncao ve() -> Int {\n    retorna fora;\n}\nINS.ve();",
            "variavel 'fora' nao definida",
            3,
        ),
    ],
)
def test_erro_cita_arquivo_e_linha_no_run_e_na_maquina_virtual(
    tmp_path, fonte, mensagem, linha
):
    (tmp_path / "p.guru").write_text(fonte, encoding="utf-8")
    interpretado = _cli("run", "p.guru", cwd=str(tmp_path))
    assert interpretado.returncode == 1
    assert mensagem in interpretado.stdout
    assert f"em p.guru, linha {linha}" in interpretado.stdout
    assert _cli("compilar", "p.guru", cwd=str(tmp_path)).returncode == 0
    compilado = _cli("executar", "p.gurub", cwd=str(tmp_path))
    assert compilado.returncode == 1
    assert compilado.stdout == interpretado.stdout
