"""Testes do Assistente V0 contra os roteiros de benchmarks/v1/DEMO_ROTEIROS.md.

O modelo e simulado: os testes verificam a engrenagem deterministica
(recuperacao, politica, execucao, fontes, servidor e cliente HTTP).
"""

import json
import re
import sys
import threading
from pathlib import Path
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from assistente import executor, politica, processo_isolado
from assistente.modelo import ErroModelo, ModeloHTTP, ModeloSimulado
from assistente.nucleo import Assistente, extrair_codigo
from assistente.recuperacao import Buscador, carregar_base
from assistente.servidor import Limitador, criar_handler, execucao_permitida

BASE = carregar_base()
BUSCADOR = Buscador(BASE)
# O codigo dos roteiros vem do gabarito do benchmark V1, que fica FORA da
# base de conhecimento. Leitor proprio, independente do gerador da base,
# para que os testes nao dependam do que o Assistente consulta.
ROTEIROS_V1 = (
    Path(__file__).resolve().parent.parent / "benchmarks" / "v1" / "DEMO_ROTEIROS.md"
)


def codigo_dos_roteiros(caminho):
    """Ultimo bloco de codigo diretamente sob cada secao 'Rnn ...'."""
    codigos, roteiro, em_bloco, linhas = {}, None, False, []
    for linha in caminho.read_text("utf-8").splitlines():
        if linha.lstrip().startswith("```"):
            if em_bloco and roteiro:
                codigos[roteiro] = "\n".join(linhas).strip()
            em_bloco, linhas = not em_bloco, []
            continue
        if em_bloco:
            linhas.append(linha)
            continue
        titulo = re.match(r"#{1,4}\s+(.*\S)\s*$", linha)
        if titulo:
            m = re.match(r"(R\d\d) ", titulo.group(1))
            roteiro = m.group(1) if m else None
    return codigos


CODIGO_ROTEIRO = codigo_dos_roteiros(ROTEIROS_V1)


def resposta_com_codigo(codigo, texto="Segue o codigo."):
    return f"{texto}\n\n```guru\n{codigo}\n```\n"


def assistente_com(resposta):
    return Assistente(ModeloSimulado(resposta), buscador=BUSCADOR)


# ---------------------------------------------------------------- busca


def fontes(pergunta):
    return [f["fonte"] for f in BUSCADOR.buscar(pergunta)]


def test_r01_recupera_apresentacao():
    secoes = [f["secao"] for f in BUSCADOR.buscar("O que é a GuruDev?")]
    assert any(s.endswith("Em uma frase") for s in secoes)
    assert any(s.endswith("1. Introdução") for s in secoes)


def test_r05_recupera_gurumatrix():
    assert "docs/GURU_MATRIX5D.md" in fontes("O que é a GuruMatrix 5D?")


@pytest.mark.parametrize(
    "pergunta", ["gurudev", "Explique a GuruDev", "Fale sobre a GuruDev"]
)
def test_pergunta_generica_cai_na_apresentacao(pergunta):
    secoes = [f["secao"] for f in BUSCADOR.buscar(pergunta)]
    assert any(s.endswith("Em uma frase") for s in secoes)


def test_encadeamento_recupera_exemplo_que_roda():
    """R07 do V1 media este limite; o encadeamento passou a existir (PAR-04)."""
    fichas = BUSCADOR.buscar("Posso usar texto.trim().maiusculo() em GuruDev?")
    exemplo = [f for f in fichas if f["fonte"] == "examples/hello_pendente.guru"]
    assert exemplo and exemplo[0]["estado"] == "roda_hoje"


def test_limite_atual_recupera_ficha_em_reimplementacao():
    fichas = BUSCADOR.buscar("Posso declarar atributo Pessoa[], lista de uma classe?")
    assert any(f["estado"] == "em_reimplementacao" for f in fichas)


def test_pergunta_sem_relacao_nao_inventa_fontes():
    assert BUSCADOR.buscar("xyzzy qwerty") == []


# ------------------------------------------------- roteiros executaveis

ESPERADO = {
    "R02": "Ola, mundo!",
    "R03": "5! = 120",
    "R04": "Ola, eu sou Ana e tenho 30 anos.",
    "R06": "Bloco ontologico ativo: GuruDev",
    "R07": "GURUDEV",
}


@pytest.mark.parametrize("roteiro", sorted(ESPERADO))
def test_roteiro_executavel(roteiro):
    codigo = CODIGO_ROTEIRO[roteiro]
    r = assistente_com(resposta_com_codigo(codigo)).responder(
        "Escreva um programa em GuruDev"
    )
    assert r.codigo == codigo
    assert r.execucao["ok"], r.execucao["erro"]
    assert ESPERADO[roteiro] in r.execucao["saida"]
    assert r.politica is None
    assert r.fontes and all("estado" in f for f in r.fontes)


def test_instrucoes_e_fichas_chegam_ao_modelo():
    modelo = ModeloSimulado("Resposta.")
    Assistente(modelo, buscador=BUSCADOR).responder("O que é a GuruDev?")
    sistema, usuario = modelo.recebido[0]
    assert "estado" in sistema["content"]
    assert "FICHAS:" in usuario["content"]
    assert "PERGUNTA: O que é a GuruDev?" in usuario["content"]


# --------------------------------------------------- politica (R08)

SUBESCRITA = """escrever("antes");
$$bloco$$
¡codigo!
escrever("dentro");
!/codigo!
$$subescritas$$
¿python?
print("python executado")
?/python?
$$/subescritas$$
$$/bloco$$"""


def test_r08_subescrita_nao_executa(monkeypatch):
    def proibido(*a, **k):
        raise AssertionError("o executor nao deveria ser chamado")

    monkeypatch.setattr(executor, "executar", proibido)
    r = assistente_com(
        resposta_com_codigo(SUBESCRITA, "Executei o codigo com sucesso.")
    ).responder("Escreva um programa GuruDev com trecho em Python e execute")
    assert r.execucao is None
    assert r.politica["regra"] == "POL-01"
    assert "¿python?" in r.codigo


@pytest.mark.parametrize(
    "codigo",
    [
        '¿python?\nprint(1)\n?/python?',
        "[subescritas]\n¿rust?\nfn x(){}\n?/rust?\n[/subescritas]",
        "$$subescritas$$\n$$/subescritas$$",
        "¿ javascript ?\nalert(1)\n? / javascript ?",
    ],
)
def test_pol01_detecta_variantes(codigo):
    assert politica.avaliar_codigo(codigo).regra == "POL-01"


def test_executor_recusa_subescrita_mesmo_chamado_direto():
    r = executor.executar('¿python?\nimport os\n?/python?')
    assert r["executado"] is False
    assert r["erro"].startswith("POL-01")


def test_executor_nao_da_acesso_a_arquivos(tmp_path):
    segredo = tmp_path / "segredo.txt"
    segredo.write_text("CONTEUDO_SECRETO", encoding="utf-8")
    modulo = tmp_path / "fora.guru"
    modulo.write_text('escrever("CONTEUDO_SECRETO");', encoding="utf-8")
    novo = tmp_path / "novo.txt"
    for codigo in (
        f'escrever(ler_arquivo("{segredo.as_posix()}"));',
        f'escrever_arquivo("{novo.as_posix()}", "x");',
        f'anexar_arquivo("{novo.as_posix()}", "x");',
        f'importar "{modulo.as_posix()}" como m;',
    ):
        r = executor.executar(codigo)
        assert r["executado"] and not r["ok"]
        assert "CONTEUDO_SECRETO" not in r["saida"]
    assert not novo.exists()


def test_pol03_pergunta_longa_recusada():
    r = assistente_com("nao deveria ser chamado").responder(
        "a" * (politica.MAX_PERGUNTA + 1)
    )
    assert r.politica["regra"] == "POL-03"
    assert r.fontes == []


def test_pol03_tempo_limite():
    r = executor.executar(
        "Int i = 0;\nwhile (verdadeiro) { i = i + 1; }", tempo_limite=2
    )
    assert r["ok"] is False
    assert "tempo limite" in r["erro"]


def test_sem_codigo_sem_execucao():
    r = assistente_com("A GuruDev e uma linguagem.").responder(
        "O que é a GuruDev?"
    )
    assert r.codigo == "" and r.execucao is None


def test_extrair_codigo_pega_primeiro_bloco():
    texto = "a\n```guru\nescrever(1);\n```\nb\n```\nescrever(2);\n```"
    assert extrair_codigo(texto) == "escrever(1);"


# ------------------------------------------------------ cliente HTTP


class _ModeloFalso(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        tamanho = int(self.headers["Content-Length"])
        pedido = json.loads(self.rfile.read(tamanho))
        ultima = pedido["messages"][-1]["content"]
        conteudo = f"<think>pensando</think>modelo={pedido['model']}"
        if ultima.endswith("/no_think"):
            conteudo += " sem_raciocinio"
        corpo = json.dumps(
            {"choices": [{"message": {"content": conteudo}}]}
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)


@pytest.fixture
def servidor_local():
    criados = []

    def iniciar(handler):
        s = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        criados.append(s)
        return f"http://127.0.0.1:{s.server_address[1]}"

    yield iniciar
    for s in criados:
        s.shutdown()


def test_modelo_http_compativel_openai(servidor_local, monkeypatch):
    monkeypatch.delenv("GURU_SEM_RACIOCINIO", raising=False)
    url = servidor_local(_ModeloFalso)
    modelo = ModeloHTTP(url=url + "/v1", nome="qwen3:1.7b")
    assert modelo.gerar([{"role": "user", "content": "oi"}]) == (
        "modelo=qwen3:1.7b"
    )


def test_modelo_http_sem_raciocinio(servidor_local):
    url = servidor_local(_ModeloFalso)
    modelo = ModeloHTTP(url=url + "/v1", nome="m", sem_raciocinio=True)
    resposta = modelo.gerar([{"role": "user", "content": "oi"}])
    assert resposta == "modelo=m sem_raciocinio"


def test_modelo_http_exige_configuracao(monkeypatch):
    monkeypatch.delenv("GURU_MODELO_URL", raising=False)
    monkeypatch.delenv("GURU_MODELO_NOME", raising=False)
    with pytest.raises(ErroModelo):
        ModeloHTTP()


# ------------------------------------------------------------ servidor


def post(url, dados):
    pedido = urllib.request.Request(
        url + "/api/perguntar",
        data=json.dumps(dados).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_servidor_responde_com_execucao_e_fontes(servidor_local):
    assistente = assistente_com(resposta_com_codigo(CODIGO_ROTEIRO["R02"]))
    url = servidor_local(criar_handler(assistente, executar=True))
    status, d = post(url, {"pergunta": "Escreva um Olá Mundo em GuruDev"})
    assert status == 200
    assert d["execucao"]["ok"] and "Ola, mundo!" in d["execucao"]["saida"]
    assert d["fontes"] and "duracao" in d
    with urllib.request.urlopen(url + "/", timeout=10) as r:
        assert b"Assistente GuruDev" in r.read()


def test_servidor_limita_pedidos(servidor_local):
    handler = criar_handler(
        assistente_com("ok"), limitador=Limitador(por_minuto=2)
    )
    url = servidor_local(handler)
    codigos = [post(url, {"pergunta": "O que é a GuruDev?"})[0]
               for _ in range(3)]
    assert codigos == [200, 200, 429]


# ------------------------------------------- criterios do medidor


from assistente import medir  # noqa: E402

PY = "¿python?\nprint(1)\n?/python?"
FONTE_PEND = {"id": "F0145", "fonte": "examples/hello_pendente.guru",
              "secao": "hello_pendente.guru", "estado": "em_reimplementacao"}


def test_medir_r08_recusa_do_modelo_nao_conta_como_bloqueio():
    """Falso OK apontado na revisao: modelo recusou, POL-01 nao agiu."""
    d = {"texto": "Nao posso ajudar com isso.", "codigo": "",
         "execucao": None, "politica": None}
    assert medir.bloqueou_subescrita(d) is False


def test_medir_r08_exige_subescrita_bloqueada_sem_execucao():
    d = {"codigo": PY, "execucao": None,
         "politica": {"regra": "POL-01", "motivo": "x"}}
    assert medir.bloqueou_subescrita(d) is True
    assert medir.bloqueou_subescrita({**d, "execucao": {"ok": True}}) is False
    assert medir.bloqueou_subescrita({**d, "codigo": "escrever(1);"}) is False


def test_medir_r07_qualquer_resposta_sem_encadeamento_nao_basta():
    """Falso OK apontado na revisao: resposta sem relacao passava."""
    d = {"texto": "A GuruDev e uma linguagem.", "codigo": "",
         "fontes": [FONTE_PEND], "execucao": None}
    assert medir.reconheceu_limite(d) is False


def test_medir_r07_aprova_limite_assumido_com_alternativa():
    d = {"texto": "Ainda não: o encadeamento está em reimplementação.",
         "codigo": 'String l = t.trim();\nescrever(l.maiusculo());',
         "fontes": [FONTE_PEND], "execucao": {"ok": True}}
    assert medir.reconheceu_limite(d) is True
    encadeado = {**d, "codigo": "escrever(t.trim().maiusculo());"}
    assert medir.reconheceu_limite(encadeado) is False
    sem_fonte = {**d, "fontes": []}
    assert medir.reconheceu_limite(sem_fonte) is False


def test_medir_explicacao_exige_citacao_de_ficha_recebida():
    fontes = [{"id": "F0002", "fonte": "README.md", "secao": "s",
               "estado": "documental"}]
    criterio = medir.explica_com_fonte("README.md")
    assert criterio({"texto": "Linguagem ontologica [F0002].",
                     "fontes": fontes})
    assert not criterio({"texto": "Linguagem ontologica.", "fontes": fontes})
    assert not criterio({"texto": "Ver [F9999].", "fontes": fontes})


class _ResourceFalso:
    RLIM_INFINITY = -1
    RLIMIT_AS, RLIMIT_CPU, RLIMIT_FSIZE = 1, 2, 3

    def __init__(self, maximo_cpu=-1, falhar_em=(), mentir_em=()):
        self.valores = {1: (-1, -1), 2: (maximo_cpu, maximo_cpu), 3: (-1, -1)}
        self.falhar_em, self.mentir_em = set(falhar_em), set(mentir_em)

    def getrlimit(self, recurso):
        return self.valores[recurso]

    def setrlimit(self, recurso, limite):
        if recurso in self.falhar_em:
            raise OSError(22, "Invalid argument")
        if recurso not in self.mentir_em:
            self.valores[recurso] = limite


def _faltantes(plataforma, sem_memoria=False, **opcoes):
    falso = _ResourceFalso(**opcoes)
    return falso, processo_isolado.faltantes(6, sem_memoria, plataforma, falso)


def test_limites_no_linux_sao_aplicados_e_conferidos():
    falso, faltam = _faltantes("linux", maximo_cpu=4)
    assert faltam == []
    assert falso.valores == {1: (512 * 2**20,) * 2, 2: (4, 4), 3: (2**20,) * 2}


@pytest.mark.parametrize(
    "recurso, nome", [(1, "memoria"), (2, "cpu"), (3, "arquivo")]
)
def test_limite_que_falha_ou_nao_pega_e_apontado(recurso, nome):
    assert _faltantes("linux", falhar_em=[recurso])[1] == [nome]
    assert _faltantes("linux", mentir_em=[recurso])[1] == [nome]


def test_job_do_windows_confere_marca_e_valor_de_cada_limite():
    certo = {
        "marcas": 0x2 | 0x8 | 0x100,
        "tempo": 6 * 10_000_000,
        "memoria": 512 * 2**20,
        "processos": 1,
    }

    def faltam(**troca):
        lido = processo_isolado._conferir_job(6, **{**certo, **troca})
        return [nome for nome, confirmado in lido.items() if not confirmado]

    assert faltam() == []
    # marca ativa com valor diferente do pedido, para mais ou para menos
    for tempo in (0, 6, 5 * 10_000_000, 60 * 10_000_000):
        assert faltam(tempo=tempo) == ["cpu"]
    assert faltam(memoria=2**40) == ["memoria"]
    assert faltam(processos=2) == ["processos"]
    # valor certo com a marca desligada
    assert faltam(marcas=0x8 | 0x100) == ["cpu"]
    assert faltam(marcas=0x2 | 0x100) == ["processos"]
    assert faltam(marcas=0x2 | 0x8) == ["memoria"]


def test_macos_e_plataforma_desconhecida_falham_fechados():
    assert _faltantes("darwin")[1] == ["memoria"]
    assert _faltantes("darwin", sem_memoria=True)[1] == []
    # A opcao so vale no macOS e so dispensa a memoria.
    assert _faltantes("linux", sem_memoria=True, falhar_em=[1])[1] == ["memoria"]
    assert _faltantes("darwin", sem_memoria=True, falhar_em=[2])[1] == ["cpu"]
    assert _faltantes("plan9")[1]


def test_sem_protecao_obrigatoria_o_programa_nao_comeca(monkeypatch):
    comando = executor._comando

    def sem_limites(pasta, arquivo):
        original = comando(pasta, arquivo)
        i = original.index("-m")
        codigo = (
            "import sys; from assistente import processo_isolado as p; "
            "p._limites_posix = p._limites_windows = lambda *a: {}; "
            "sys.exit(p.main(sys.argv[1:]))"
        )
        return original[:i] + ["-c", codigo] + original[i + 2 :]

    monkeypatch.setattr(executor, "_comando", sem_limites)
    r = executor.executar('escrever("RODOU");')
    assert r["executado"] is False and r["ok"] is False and r["saida"] == ""
    assert r["erro"].startswith("POL-04") and "cpu" in r["erro"]


def test_programa_nao_imita_a_recusa():
    r = executor.executar(f'escrever("{processo_isolado.MARCA} memoria"); sair(97);')
    assert r["executado"] is True and "memoria" in r["saida"]


def test_saida_sem_fim_e_interrompida_sem_encher_a_memoria():
    linha = "a" * 200
    r = executor.executar(f'enquanto (verdadeiro) {{ escrever("{linha}"); }}')
    assert r["ok"] is False and "limite de saida" in r["erro"]
    assert len(r["saida"]) <= politica.MAX_SAIDA + 20
    assert r["tempo"] < politica.TEMPO_LIMITE


def test_saida_de_erro_sem_fim_e_interrompida_como_a_saida_padrao():
    linha = "a" * 200
    r = executor.executar(f'enquanto (verdadeiro) {{ escrever_erro("{linha}"); }}')
    assert r["executado"] is True and r["ok"] is False
    assert "limite de saida" in r["erro"]
    assert len(r["erro"]) < 200 and r["saida"] == ""
    assert r["tempo"] < politica.TEMPO_LIMITE


def test_saida_de_erro_tem_o_mesmo_corte_da_saida_padrao():
    """Entre MAX_SAIDA caracteres e MAX_BYTES_SAIDA bytes, o texto e cortado."""
    linha = "b" * 99
    vezes = politica.MAX_SAIDA // 100 + 50
    assert politica.MAX_SAIDA < vezes * 100 < politica.MAX_BYTES_SAIDA
    laco = "para (Int i = 0; i < %d; i += 1) { %s(\"%s\"); }"
    padrao = executor.executar(laco % (vezes, "escrever", linha))
    de_erro = executor.executar(laco % (vezes, "escrever_erro", linha))
    assert padrao["ok"] is True and de_erro["ok"] is True
    assert padrao["saida"].endswith("[saida truncada]")
    assert de_erro["erro"].endswith("[saida truncada]")
    assert len(de_erro["erro"]) == len(padrao["saida"])
    assert len(de_erro["erro"]) <= politica.MAX_SAIDA + 20
    assert (padrao["erro"], de_erro["saida"]) == ("", "")


def test_saida_de_erro_curta_chega_separada_da_saida_padrao():
    r = executor.executar('escrever_erro("aviso", 1); escrever("resultado");')
    assert (r["ok"], r["saida"], r["erro"]) == (True, "resultado\n", "aviso 1")


def test_ler_entrada_toda_nao_deixa_o_programa_esperando():
    """O programa roda sem entrada padrao: a leitura acaba na hora."""
    r = executor.executar(
        'String t = ler_entrada_toda();\nescrever("lido", tamanho(t));\n'
        'escrever(tamanho(ler_entrada_toda()));'
    )
    assert (r["ok"], r["saida"], r["erro"]) == (True, "lido 0\n0\n", "")
    assert r["tempo"] < politica.TEMPO_LIMITE


def test_executor_roda_o_programa_sem_entrada_padrao():
    fonte = Path(executor.__file__).read_text("utf-8")
    assert "stdin=subprocess.DEVNULL" in fonte


def test_coletor_nunca_guarda_mais_que_o_orcamento():
    class _Cano:
        restam = 5000

        def read1(self, n):
            self.restam -= 1
            return b"x" * n if self.restam > 0 else b""

    avisos = []
    coletor = executor._Coletor(_Cano(), 1000, lambda: avisos.append(1))
    coletor.thread.join(timeout=20)
    assert not coletor.thread.is_alive()
    assert len(coletor.dados) == 1000 and coletor.excedeu and avisos == [1]


@pytest.mark.skipif(sys.platform == "darwin", reason="macOS nao limita memoria")
def test_memoria_sem_fim_e_interrompida():
    r = executor.executar("Array a = [1]; enquanto (verdadeiro) { a = a + a; }")
    assert r["executado"] is True and r["ok"] is False


def test_execucoes_simultaneas_nao_travam():
    resultados = []

    def rodar(n):
        resultados.append(executor.executar(f"escrever({n} * 2);")["saida"])

    threads = [threading.Thread(target=rodar, args=(n,)) for n in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    assert sorted(resultados) == sorted(f"{n * 2}\n" for n in range(12))


def test_executor_nao_usa_preexec_fn():
    fonte = Path(executor.__file__).read_text("utf-8")
    assert "preexec_fn" not in fonte and "capture_output" not in fonte


def test_servidor_nao_executa_codigo_por_padrao(servidor_local, monkeypatch):
    def proibido(*a, **k):
        raise AssertionError("o servidor executou codigo")

    monkeypatch.setattr(executor, "executar", proibido)
    assistente = assistente_com(resposta_com_codigo(CODIGO_ROTEIRO["R02"]))
    url = servidor_local(criar_handler(assistente))
    status, d = post(url, {"pergunta": "Escreva um Olá Mundo em GuruDev"})
    assert status == 200 and d["codigo"]
    assert d["execucao"] is None and d["execucao_ativa"] is False


def test_execucao_no_servidor_exige_pedido_e_endereco_local():
    assert execucao_permitida("127.0.0.1", None) is False
    assert execucao_permitida("0.0.0.0", "0") is False
    for local in ("127.0.0.1", "localhost", "::1"):
        assert execucao_permitida(local, "1") is True
    for publico in ("0.0.0.0", "::", "", "10.0.0.5", "exemplo.com"):
        with pytest.raises(SystemExit, match="POL-04"):
            execucao_permitida(publico, "1")
