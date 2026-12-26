"""Arquivos em UTF-8, argumentos e codigo de saida (STD-03)."""

import os
import subprocess
import sys

import pytest

from gurudev import GuruDevError, Interpreter, Permissoes, interpretar, parse
from gurudev.sistema import NOMES_SISTEMA, Sistema

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rodar(codigo, permissoes=None, argumentos=None):
    interp = Interpreter(permissoes=permissoes, argumentos=argumentos)
    return interp.interpretar(parse(codigo))


def _texto(caminho):
    """Caminho como literal de texto GuruDev (barras do Windows escapadas)."""
    return '"' + str(caminho).replace("\\", "\\\\") + '"'


# ---------------------------------------------------------------- arquivos


def test_gravar_ler_acrescentar_e_verificar(tmp_path, capsys):
    alvo = tmp_path / "notas.txt"
    _rodar(
        f"""
String caminho = {_texto(alvo)};
escrever(arquivo_existe(caminho));
escrever_arquivo(caminho, "primeira\\n");
anexar_arquivo(caminho, "segunda\\n");
escrever(arquivo_existe(caminho));
escrever(ler_arquivo(caminho));
escrever_arquivo(caminho, "substituido");
escrever(ler_arquivo(caminho));
""",
        permissoes=Permissoes.todas(),
    )
    assert capsys.readouterr().out == (
        "falso\nverdadeiro\nprimeira\nsegunda\n\nsubstituido\n"
    )
    assert alvo.read_bytes() == b"substituido"


def test_texto_em_utf8_e_quebras_de_linha_preservadas(tmp_path, capsys):
    alvo = tmp_path / "acentos.txt"
    _rodar(
        f'escrever_arquivo({_texto(alvo)}, "ação\\r\\nmaçã — 日本\\n");',
        permissoes=Permissoes.todas(),
    )
    assert alvo.read_bytes() == "ação\r\nmaçã — 日本\n".encode("utf-8")
    _rodar(
        f"String t = ler_arquivo({_texto(alvo)}); escrever(tamanho(t));",
        permissoes=Permissoes.todas(),
    )
    assert capsys.readouterr().out == "16\n"


def test_arquivo_existe_so_vale_para_arquivo(tmp_path, capsys):
    _rodar(
        f"escrever(arquivo_existe({_texto(tmp_path)}));",
        permissoes=Permissoes.todas(),
    )
    assert capsys.readouterr().out == "falso\n"


@pytest.mark.parametrize(
    "oracao, mensagem",
    [
        ('ler_arquivo("{dir}/nada.txt");', "arquivo nao encontrado"),
        ('ler_arquivo("{dir}");', "o caminho e uma pasta|negou o acesso"),
        ('ler_arquivo("{dir}/latin1.txt");', "nao esta em UTF-8"),
        ('ler_arquivo("");', "o caminho nao pode ser vazio"),
        ("ler_arquivo(1);", "espera String no argumento 1"),
        ("ler_arquivo();", "espera 1 argumento"),
        ('escrever_arquivo("{dir}/x.txt");', "espera 2 argumento"),
        ('escrever_arquivo("{dir}/x.txt", 5);', "espera String no argumento 2"),
        ('escrever_arquivo("{dir}/sem/pasta/x.txt", "a");', "arquivo nao encontrado"),
        ('escrever_arquivo("{dir}", "a");', "o caminho e uma pasta|negou o acesso"),
        ('anexar_arquivo("{dir}/sem/pasta/x.txt", "a");', "nao encontrado"),
        ("arquivo_existe(nulo);", "espera String no argumento 1"),
        ('escrever_arquivo("{dir}/s.txt", "\\uD800");', "sem representacao em UTF-8"),
    ],
)
def test_erros_de_arquivo_sao_da_linguagem(oracao, mensagem, tmp_path):
    (tmp_path / "latin1.txt").write_bytes("ação".encode("latin-1"))
    pasta = str(tmp_path).replace("\\", "/")
    with pytest.raises(GuruDevError, match=mensagem):
        _rodar(oracao.replace("{dir}", pasta), permissoes=Permissoes.todas())


# ---------------------------------------------------------------- permissoes


@pytest.mark.parametrize(
    "oracao",
    [
        'ler_arquivo("{arq}");',
        'arquivo_existe("{arq}");',
        'escrever_arquivo("{arq}", "x");',
        'anexar_arquivo("{arq}", "x");',
    ],
)
def test_uso_embutido_nao_acessa_arquivos_sem_permissao(oracao, tmp_path):
    alvo = tmp_path / "dado.txt"
    alvo.write_text("original", encoding="utf-8")
    codigo = oracao.replace("{arq}", str(alvo).replace("\\", "/"))
    for executar in (
        lambda: interpretar(codigo),
        lambda: Interpreter().interpretar(parse(codigo)),
        lambda: _rodar(codigo, permissoes=Permissoes.nenhuma()),
    ):
        with pytest.raises(GuruDevError, match="acesso a arquivos nao permitido"):
            executar()
    assert alvo.read_text(encoding="utf-8") == "original"


def test_permissoes_separadas_de_leitura_e_gravacao(tmp_path):
    alvo = str(tmp_path / "dado.txt").replace("\\", "/")
    so_leitura = Permissoes(ler=True)
    with pytest.raises(GuruDevError, match="permissao de gravacao"):
        _rodar(f'escrever_arquivo("{alvo}", "x");', permissoes=so_leitura)
    so_gravacao = Permissoes(gravar=True)
    _rodar(f'escrever_arquivo("{alvo}", "x");', permissoes=so_gravacao)
    with pytest.raises(GuruDevError, match="permissao de leitura"):
        _rodar(f'ler_arquivo("{alvo}");', permissoes=so_gravacao)


def test_raiz_limita_leitura_e_gravacao(tmp_path, capsys):
    dentro = tmp_path / "dentro"
    dentro.mkdir()
    (tmp_path / "fora.txt").write_text("segredo", encoding="utf-8")
    permissoes = Permissoes.todas(raiz=str(dentro))
    base = str(dentro).replace("\\", "/")
    _rodar(
        f'escrever_arquivo("{base}/ok.txt", "a");'
        f'escrever(ler_arquivo("{base}/ok.txt"));',
        permissoes=permissoes,
    )
    assert capsys.readouterr().out == "a\n"
    for oracao in (
        f'ler_arquivo("{base}/../fora.txt");',
        f'escrever_arquivo("{base}/../novo.txt", "x");',
        f'arquivo_existe("{base}/../fora.txt");',
    ):
        with pytest.raises(GuruDevError, match="fora da pasta permitida"):
            _rodar(oracao, permissoes=permissoes)
    assert not (tmp_path / "novo.txt").exists()


def test_permissoes_invalidas_sao_recusadas_pelo_hospedeiro():
    with pytest.raises(TypeError):
        Interpreter(permissoes=True)
    assert "ler=False" in repr(Permissoes.nenhuma())
    assert set(NOMES_SISTEMA) == set(Sistema().nativas())


# ---------------------------------------------------------------- argumentos


def test_argumentos_chegam_como_lista_de_textos(capsys):
    _rodar(
        "Array a = args(); escrever(tamanho(a), a[0], a[1], tipo_de(a[1]));",
        argumentos=["entrada.txt", 42],
    )
    assert capsys.readouterr().out == "2 entrada.txt 42 String\n"


def test_argumentos_sem_valores_e_copia_independente(capsys):
    _rodar(
        'Array a = args(); a.adicionar("x"); ' "escrever(tamanho(a), tamanho(args()));"
    )
    assert capsys.readouterr().out == "1 0\n"
    with pytest.raises(GuruDevError, match="espera 0 argumento"):
        _rodar("args(1);")


# ---------------------------------------------------------------- saida


def test_sair_encerra_e_guarda_o_codigo(capsys):
    interp = _rodar('escrever("antes"); sair(3); escrever("depois");')
    assert interp.codigo_saida == 3
    assert capsys.readouterr().out == "antes\n"
    assert _rodar("sair(0);").codigo_saida == 0
    assert _rodar("Int x = 1;").codigo_saida is None


def test_sair_dentro_de_funcao_laco_e_bloco_com_compensacao(capsys):
    interp = _rodar("""
funcao parar(Int n) { enquanto (verdadeiro) { se (n > 0) { sair(n); } } }
$$bloco$$
¡codigo!
parar(9);
!/codigo!
$$compensacao$$
$$erro]
escrever("compensou");
$$/erro$$
$$/compensacao$$
$$/bloco$$
escrever("depois");
""")
    assert interp.codigo_saida == 9
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "oracao, mensagem",
    [
        ("sair(256);", "entre 0 e 255"),
        ("sair(-1);", "entre 0 e 255"),
        ('sair("1");', "espera Int no argumento 1"),
        ("sair(1.5);", "espera Int no argumento 1"),
        ("sair(1, 2);", "espera 1 argumento"),
        ("sair();", "espera 1 argumento"),
    ],
)
def test_sair_com_codigo_invalido(oracao, mensagem):
    with pytest.raises(GuruDevError, match=mensagem):
        _rodar(oracao)


def test_funcoes_de_sistema_valem_como_valor_e_podem_ser_redefinidas(capsys):
    _rodar(
        "Funcao f = args; escrever(tamanho(f()));"
        "funcao sair(Int n) -> Int { retorna n + 1; } escrever(sair(1));"
    )
    assert capsys.readouterr().out == "0\n2\n"


# ---------------------------------------------------------------- CLI


def _cli(*args, cwd=None, entrada=None):
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", *args],
        cwd=cwd or RAIZ,
        input=entrada,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
    )


def test_cli_passa_argumentos_e_devolve_codigo_de_saida(tmp_path):
    prog = tmp_path / "args.guru"
    prog.write_text(
        'Array a = args();\nescrever(a.juntar("|"));\nsair(tamanho(a));\n',
        encoding="utf-8",
    )
    # tudo o que vem depois do arquivo e do programa, inclusive "--" e "-x"
    r = _cli("run", str(prog), "um", "dois", "--", "--tres", "-4")
    assert r.stdout == "um|dois|--|--tres|-4\n"
    assert r.returncode == 5
    r = _cli(str(prog))  # sem argumentos e sem o comando run
    assert (r.stdout, r.returncode) == ("\n", 0)
    # opcao do gurudev depois do arquivo tambem e argumento do programa
    r = _cli("run", str(prog), "--debug", "--sem-arquivos", "x")
    assert (r.stdout, r.returncode) == ("--debug|--sem-arquivos|x\n", 3)
    r = _cli("run", str(prog), "-n", "5", "--formato=csv")
    assert (r.stdout, r.returncode) == ("-n|5|--formato=csv\n", 3)
    r = _cli("run", "--debug", str(prog), "a")  # opcao antes do arquivo
    assert r.stdout.endswith("a\n") and r.returncode == 1
    # opcao desconhecida antes do arquivo: erro, nada e executado
    r = _cli("run", "--nao-existe", str(prog), "a")
    assert r.returncode == 1 and "opcao desconhecida '--nao-existe'" in r.stdout
    assert "a\n" not in r.stdout


def test_args_devolve_so_textos_do_usuario_sem_o_nome_do_programa(tmp_path):
    prog = tmp_path / "tipos.guru"
    prog.write_text(
        "para (String a : args()) { escrever(tipo_de(a) + \" \" + a); }\n"
        "escrever(tamanho(args()));\n",
        encoding="utf-8",
    )
    r = _cli("run", str(prog), "7", "verdadeiro", "3.5")
    assert r.stdout == "String 7\nString verdadeiro\nString 3.5\n3\n"
    assert str(prog) not in r.stdout and "tipos.guru" not in r.stdout


def test_cli_le_e_grava_arquivos_e_pode_ser_restrita(tmp_path):
    prog = tmp_path / "copia.guru"
    prog.write_text(
        'escrever_arquivo("saida.txt", ler_arquivo("entrada.txt").maiusculo());\n',
        encoding="utf-8",
    )
    (tmp_path / "entrada.txt").write_text("olá", encoding="utf-8")
    r = _cli("run", str(prog), cwd=str(tmp_path))
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "saida.txt").read_text(encoding="utf-8") == "OLÁ"

    r = _cli("run", "--sem-arquivos", str(prog), cwd=str(tmp_path))
    assert r.returncode == 1
    assert "acesso a arquivos nao permitido" in r.stdout

    outra = tmp_path / "outra"
    outra.mkdir()
    r = _cli("run", f"--raiz-arquivos={outra}", str(prog), cwd=str(tmp_path))
    assert r.returncode == 1
    assert "fora da pasta permitida" in r.stdout
    r = _cli("run", "--raiz-arquivos", str(tmp_path / "nao_ha"), str(prog))
    assert r.returncode == 1 and "pasta existente" in r.stdout


def test_cli_mostra_arquivo_e_linha_do_erro(tmp_path):
    (tmp_path / "util.guru").write_text(
        "funcao primeiro(Array a) -> Int {\n    retorna a[0];\n}\n", encoding="utf-8"
    )
    prog = tmp_path / "prog.guru"
    prog.write_text(
        'importar "util.guru" como util;\n\nescrever(util.primeiro([]));\n',
        encoding="utf-8",
    )
    r = _cli("run", str(prog))
    assert r.returncode == 1
    assert "erro em runtime — GuruDevError: indice 0 fora dos limites" in r.stdout
    assert f"  em {tmp_path / 'util.guru'}, linha 2" in r.stdout
    assert "Traceback" not in r.stdout + r.stderr

    ruim = tmp_path / "ruim.guru"
    ruim.write_text("Int x = 1;\nInt y = ;\n", encoding="utf-8")
    r = _cli("run", str(ruim))
    assert r.returncode == 1
    assert "na linha 2" in r.stdout and f"  em {ruim}" in r.stdout


def test_cli_arquivo_que_nao_e_utf8(tmp_path):
    prog = tmp_path / "latin.guru"
    prog.write_bytes('escrever("ação");'.encode("latin-1"))
    r = _cli("run", str(prog))
    assert r.returncode == 1
    assert "nao esta em UTF-8" in r.stdout
    assert "Traceback" not in r.stdout + r.stderr


def test_cli_opcao_de_recursao_invalida(tmp_path):
    prog = tmp_path / "p.guru"
    prog.write_text("Int x = 1;\n", encoding="utf-8")
    for valor in ("abc", "0", "999999999"):
        r = _cli("run", f"--max-recursao={valor}", str(prog))
        assert r.returncode == 1
        assert "--max-recursao espera um inteiro" in r.stdout


def test_modo_interativo_encerra_com_sair(tmp_path):
    r = _cli("repl", entrada='escrever("a")\nsair(5)\nescrever("b")\n')
    assert r.returncode == 5
    assert "gurudev> a\n" in r.stdout and "b\n" not in r.stdout.split("a\n", 1)[1]
