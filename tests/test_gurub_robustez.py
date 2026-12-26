"""Iteradores no verificador, limites do serializador e gravacao atomica."""

import os
import subprocess
import sys

import pytest

from gurudev import GuruDevError, compilar_fonte, gurub, ir
from gurudev.gurub import desserializar, gravar, invalidar, serializar
from gurudev.ir import Instrucao

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "gurudev.cli", *map(str, args)],
        cwd=cwd or RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
    )


# ------------------------------------------------------------- iteradores


def _verificar(*instrucoes):
    """Verifica um bloco principal; a constante 0 e o inteiro 1."""
    programa = ir.ProgramaIR(fonte="t.guru")
    programa.constantes = [1, "x"]
    programa.blocos = [
        ir.BlocoIR(instrucoes=[Instrucao(op, args) for op, *args in instrucoes])
    ]
    for instr in programa.blocos[0].instrucoes:
        instr.args = tuple(instr.args)
    return ir.verificar(programa)


LISTA = ("BUILD_LIST", 0)


def test_para_cada_bem_formado_passa():
    _verificar(LISTA, ("ITER",), ("FOR_NEXT", 5), ("POP",), ("JUMP", 2), ("HALT",))


@pytest.mark.parametrize(
    "instrucoes, trecho",
    [
        # valor comum onde deveria haver iterador
        (
            [LISTA, ("FOR_NEXT", 4), ("POP",), ("JUMP", 1), ("HALT",)],
            "FOR_NEXT sem iterador no topo",
        ),
        # iterador existe, mas ha um valor por cima dele
        (
            [LISTA, ("ITER",), ("LOAD", 0), ("FOR_NEXT", 4), ("HALT",)],
            "FOR_NEXT sem iterador no topo",
        ),
        # iterador usado como valor
        ([LISTA, ("ITER",), ("NOT",), ("POP",), ("HALT",)], "iterador como valor"),
        ([LISTA, ("ITER",), ("ITER",), ("HALT",)], "iterador como valor"),
        (
            [LISTA, ("ITER",), ("LOAD", 0), ("ADD",), ("POP",), ("HALT",)],
            "iterador como valor",
        ),
        ([LISTA, ("ITER",), ("BUILD_LIST", 1), ("HALT",)], "iterador como valor"),
        # dois caminhos com a mesma altura: um com iterador, outro sem
        (
            [
                ("LOAD", 0),
                ("JUMP_IF_FALSE", 5),
                LISTA,
                ("ITER",),
                ("JUMP", 6),
                LISTA,
                ("POP",),
                ("HALT",),
            ],
            "iteradores inconsistentes entre caminhos",
        ),
    ],
)
def test_iterador_mal_usado_e_recusado_na_carga(instrucoes, trecho):
    with pytest.raises(GuruDevError) as erro:
        _verificar(*instrucoes)
    assert trecho in str(erro.value)


def test_iteradores_demais():
    muitos = [LISTA, ("ITER",)] * (ir.MAX_ITERADORES + 1)
    with pytest.raises(GuruDevError, match="iteradores demais"):
        _verificar(*muitos, ("HALT",))


@pytest.mark.parametrize(
    "fonte",
    [
        "Array a=[[1,2],[3]]; para (Array b : a) { para (Int v : b) "
        "{ se (v==1) { continua; } se (v==2) { quebra; } escrever(v); } }",
        "funcao f(Array a) -> Int { para (Int v : a) { para (Int w : a) "
        "{ se (w==2) { return w; } } } return 0; } escrever(f([1,2]));",
        "para (Int v : [1,2]) { quebra; escrever(v); } escrever(3);",
        "para (Int v : [1]) { escrever([v, v + 1].tamanho() * (v - 3)); }",
    ],
)
def test_lacos_do_compilador_continuam_aceitos(fonte):
    desserializar(serializar(compilar_fonte(fonte, "p.guru")))


# ------------------------------------------- limites iguais aos do carregador


def test_serializador_recusa_linha_que_o_carregador_recusaria(monkeypatch):
    programa = compilar_fonte(f'escrever("{"a" * 300}");', "p.guru")
    dados = serializar(programa)
    maior = max(len(linha) for linha in dados.decode("utf-8").split("\n"))
    monkeypatch.setattr(gurub, "MAX_LINHA", maior)
    assert desserializar(serializar(programa))
    monkeypatch.setattr(gurub, "MAX_LINHA", maior - 1)
    with pytest.raises(GuruDevError, match="compilar: .*linha com mais de"):
        serializar(programa)


def test_serializador_recusa_tamanho_que_o_carregador_recusaria(monkeypatch):
    programa = compilar_fonte("escrever(1);", "p.guru")
    tamanho = len(serializar(programa))
    monkeypatch.setattr(gurub, "MAX_BYTES", tamanho)
    assert desserializar(serializar(programa))
    monkeypatch.setattr(gurub, "MAX_BYTES", tamanho - 1)
    with pytest.raises(GuruDevError, match="compilar: .*mais de .* bytes"):
        serializar(programa)


def test_programa_grande_demais_falha_na_compilacao_e_nao_na_carga(tmp_path):
    # Cada texto cabe no limite de texto; juntos, passam de 16 MiB.
    fonte = "".join(f'String s{n} = "{n:02d}{"a" * 999_990}";\n' for n in range(18))
    arquivo = tmp_path / "grande.guru"
    arquivo.write_text(fonte, encoding="utf-8")
    r = _cli("compilar", arquivo)
    assert r.returncode == 1 and "bytes" in r.stdout
    assert os.listdir(tmp_path) == ["grande.guru"]


# --------------------------------------------- gravacao atomica e invalidacao


def test_gravacao_interrompida_preserva_o_arquivo_inteiro(tmp_path, monkeypatch):
    destino = tmp_path / "p.gurub"
    antigo = gravar(compilar_fonte("escrever(1);", "p.guru"), destino)

    def falha(*a):
        raise OSError("disco cheio")

    monkeypatch.setattr(gurub.os, "replace", falha)
    with pytest.raises(GuruDevError, match="nao foi possivel gravar"):
        gravar(compilar_fonte("escrever(2);", "p.guru"), destino)
    assert destino.read_bytes() == antigo
    assert os.listdir(tmp_path) == ["p.gurub"]  # sem arquivo temporario


@pytest.mark.parametrize(
    "ruim", ["classe A { }", "Int x = ;", 'importar "x.guru" como x;']
)
def test_compilacao_que_falha_remove_o_gurub_antigo(tmp_path, ruim):
    fonte = tmp_path / "p.guru"
    fonte.write_text("escrever(1);", encoding="utf-8")
    assert _cli("compilar", fonte).returncode == 0
    fonte.write_text(ruim, encoding="utf-8")
    r = _cli("compilar", fonte)
    assert r.returncode == 1 and "de compilacao anterior, removido" in r.stdout
    assert os.listdir(tmp_path) == ["p.guru"]


def test_fonte_ilegivel_tambem_invalida(tmp_path):
    fonte = tmp_path / "p.guru"
    fonte.write_text("escrever(1);", encoding="utf-8")
    assert _cli("compilar", fonte).returncode == 0
    fonte.write_bytes(b"\xff\xfe\x00")
    assert _cli("compilar", fonte).returncode == 1
    assert not (tmp_path / "p.gurub").exists()


def test_invalidar_so_apaga_gurub_de_verdade(tmp_path):
    fonte = tmp_path / "p.guru"
    fonte.write_text("classe A { }", encoding="utf-8")
    alheio = tmp_path / "notas.gurub"
    alheio.write_text("minhas notas", encoding="utf-8")
    texto = tmp_path / "notas.txt"
    texto.write_text("[HEADER]\nSignature: GURU\n", encoding="utf-8")
    assert _cli("compilar", f"--saida={alheio}", fonte).returncode == 1
    assert _cli("compilar", f"--saida={texto}", fonte).returncode == 1
    assert alheio.read_text("utf-8") == "minhas notas" and texto.exists()
    assert invalidar(tmp_path / "nao_existe.gurub") is False
    pasta = tmp_path / "pasta.gurub"
    pasta.mkdir()
    assert invalidar(pasta) is False and pasta.is_dir()


@pytest.mark.parametrize("opcao", [False, True])
def test_fonte_ausente_tambem_invalida(tmp_path, opcao):
    fonte = tmp_path / "p.guru"
    saida = tmp_path / ("outro.gurub" if opcao else "p.gurub")
    args = ["compilar", *([f"--saida={saida}"] if opcao else []), fonte]
    fonte.write_text("escrever(1);", encoding="utf-8")
    assert _cli(*args).returncode == 0 and saida.exists()
    fonte.unlink()
    r = _cli(*args)
    assert r.returncode == 1
    assert "nao encontrado" in r.stdout and "removido" in r.stdout
    assert os.listdir(tmp_path) == []
    r = _cli(*args)  # sem artefato antigo: so o erro da fonte
    assert r.returncode == 1 and "nao encontrado" in r.stdout
    assert "removido" not in r.stdout and "aviso" not in r.stdout


def test_fonte_ausente_preserva_arquivo_alheio(tmp_path):
    alheio = tmp_path / "notas.gurub"
    alheio.write_text("minhas notas", encoding="utf-8")
    r = _cli("compilar", f"--saida={alheio}", tmp_path / "nao_existe.guru")
    assert r.returncode == 1 and "DESATUALIZADO" not in r.stdout
    assert alheio.read_text("utf-8") == "minhas notas"


@pytest.mark.parametrize("fonte_existe", [False, True])
def test_artefato_que_nao_pode_ser_removido_gera_aviso(
    tmp_path, monkeypatch, capsys, fonte_existe
):
    from gurudev import cli

    fonte = tmp_path / "p.guru"
    destino = tmp_path / "p.gurub"
    antigo = gravar(compilar_fonte("escrever(1);", "p.guru"), destino)
    if fonte_existe:
        fonte.write_text("Int x = ;", encoding="utf-8")

    def negado(*a, **k):
        raise PermissionError(13, "negado")

    monkeypatch.setattr(gurub.os, "unlink", negado)
    with pytest.raises(SystemExit) as fim:
        cli._compilar([str(fonte)])
    monkeypatch.undo()
    texto = capsys.readouterr().out
    assert fim.value.code == 1
    assert "aviso: nao foi possivel remover" in texto and "DESATUALIZADO" in texto
    assert str(destino) in texto and "removido." not in texto
    assert destino.read_bytes() == antigo


def test_artefato_que_nao_pode_ser_lido_tambem_gera_erro(tmp_path, monkeypatch):
    destino = tmp_path / "p.gurub"
    gravar(compilar_fonte("escrever(1);", "p.guru"), destino)

    def negado(*a, **k):
        raise PermissionError(13, "negado")

    monkeypatch.setattr(gurub, "open", negado, raising=False)
    with pytest.raises(GuruDevError, match="nao foi possivel remover"):
        invalidar(destino)
    assert destino.exists()
