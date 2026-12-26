"""`gurudev check`: confere o programa sem executar."""

import os
import subprocess
import sys

from gurudev.verificacao import verificar_arquivo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", *args],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
    )


def _escrever(tmp_path, nome, texto):
    destino = tmp_path / nome
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    return destino


def test_check_nao_executa_o_programa(tmp_path):
    marca = tmp_path / "marca.txt"
    caminho = str(marca).replace("\\", "/")
    prog = _escrever(
        tmp_path,
        "prog.guru",
        f'escrever("executou");\nescrever_arquivo("{caminho}", "x");\nsair(9);\n',
    )
    r = _cli("check", str(prog))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "sem erros (1 arquivo(s) conferido(s))" in r.stdout
    assert "executou" not in r.stdout
    assert not marca.exists()


def test_check_segue_importacoes_sem_executar(tmp_path):
    _escrever(tmp_path, "lib/a.guru", 'importar "b.guru" como b;\nescrever("a");\n')
    _escrever(tmp_path, "lib/b.guru", 'escrever("b");\n')
    prog = _escrever(
        tmp_path,
        "prog.guru",
        'importar "lib/a.guru" como a;\nimportar "lib/b.guru" como b;\n',
    )
    r = _cli("check", str(prog))
    assert r.returncode == 0, r.stdout
    assert "3 arquivo(s) conferido(s)" in r.stdout
    assert r.stdout.count("\n") == 1


def test_check_aponta_arquivo_e_linha_de_cada_problema(tmp_path):
    _escrever(tmp_path, "quebrado.guru", "Int x = 1;\n\nInt y = ;\n")
    _escrever(tmp_path, "ciclo.guru", 'importar "prog.guru" como p;\n')
    prog = _escrever(
        tmp_path,
        "prog.guru",
        'importar "quebrado.guru" como q;\n'
        'importar "nada.guru" como n;\n'
        'importar "dados.csv" como d;\n'
        'importar "ciclo.guru" como c;\n'
        'funcao f() { importar "quebrado.guru" como z; }\n',
    )
    r = _cli("check", str(prog))
    assert r.returncode == 1
    linhas = r.stdout.splitlines()
    assert f"{tmp_path / 'quebrado.guru'}:3: erro: Erro sintático" in linhas[0]
    assert f"{prog}:2: erro: importar: arquivo nao encontrado: 'nada.guru'" in linhas
    assert f"{prog}:3: erro: importar: esperado arquivo .guru" in r.stdout
    assert (
        f"{tmp_path / 'ciclo.guru'}:1: erro: importacao circular: "
        "prog.guru -> ciclo.guru -> prog.guru"
    ) in linhas
    assert f"{prog}:5: erro: importar so pode aparecer no nivel do arquivo" in linhas
    assert linhas[-1] == "gurudev check: 5 problema(s) em 3 arquivo(s)."


def test_check_erro_lexico_e_arquivo_vazio(tmp_path):
    lexico = _escrever(tmp_path, "lexico.guru", "Int x = 10 @;\n")
    r = _cli("check", str(lexico))
    assert r.returncode == 1
    assert f"{lexico}:1: erro: Caractere ilegal '@'" in r.stdout

    vazio = _escrever(tmp_path, "vazio.guru", "// so comentario\n")
    r = _cli("check", str(vazio))
    assert r.returncode == 1
    assert "fim inesperado do arquivo" in r.stdout

    latin = tmp_path / "latin.guru"
    latin.write_bytes("// ação".encode("latin-1"))
    resultado = verificar_arquivo(str(latin))
    assert not resultado.ok
    assert "UTF-8" in resultado.problemas[0].texto()


def test_check_uso_incorreto():
    r = _cli("check")
    assert r.returncode == 1 and "especifique um arquivo" in r.stdout
    r = _cli("check", "nao_existe.guru")
    assert r.returncode == 1 and "nao encontrado" in r.stdout
    r = _cli("check", os.path.join(RAIZ, "pyproject.toml"))
    assert r.returncode == 1 and "esperado arquivo .guru" in r.stdout


def test_check_dos_exemplos():
    # ontologico.guru declara nivel="basico", que nao pertence ao eixo k da
    # GuruMatrix: o check aponta; os demais exemplos passam.
    pasta = os.path.join(RAIZ, "examples")
    com_problema = {}
    for nome in sorted(os.listdir(pasta)):
        if nome.endswith(".guru"):
            resultado = verificar_arquivo(os.path.join(pasta, nome))
            if not resultado.ok:
                com_problema[nome] = [p.texto() for p in resultado.problemas]
    assert list(com_problema) == ["ontologico.guru"], com_problema
    (texto,) = com_problema["ontologico.guru"]
    assert 'ontologico.guru:16: erro: nivel="basico" esta fora do eixo k' in texto
