"""Guia de inicio e referencia da linguagem: todo trecho e executado aqui.

Convencoes dos documentos conferidos (docs/GUIA_INICIO.md,
docs/REFERENCIA_LINGUAGEM.md, docs/SINTAXE.md e docs/SINTAXE_EN.md):

    ```guru                    programa; roda no interpretador
    ```saida                   logo depois: a saida exata do programa
    ```erro                    logo depois: mensagem exata do erro e "linha N"
    ```guru arquivo=nome.guru  arquivo gravado na pasta de trabalho do documento
    ```texto arquivo=nome.txt  arquivo de dados gravado na mesma pasta
    ```console                 "$ gurudev ..." seguido da saida exata;
                               "[codigo de saida: N]" quando nao e zero;
                               no fim do comando, "< arquivo" entrega o arquivo
                               como entrada padrao e "2> arquivo" grava nele a
                               saida de erro; sem "<", a entrada e vazia
    ```python                  programa Python (uso embutido), seguido de ```saida

Nao ha outro tipo de trecho: o que nao pode ser executado fica em texto ou
em tabela. Os programas tambem rodam na GVM quando o compilador os aceita, e
o resultado tem de ser igual ao do interpretador.
"""

import contextlib
import io
import os
import re
import shlex
import subprocess
import sys

import pytest

from gurudev import GVM, GuruDevError, Permissoes
from gurudev.compilador import compilar
from gurudev.gurub import desserializar, serializar
from gurudev.interpreter import Interpreter
from gurudev.parser import parse_com_erros

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCUMENTOS = ("GUIA_INICIO.md", "REFERENCIA_LINGUAGEM.md")
# Resumo de sintaxe, em portugues e em ingles: mesmas convencoes e minimos.
DOCUMENTOS_CURTOS = ("SINTAXE.md", "SINTAXE_EN.md")
TODOS = DOCUMENTOS + DOCUMENTOS_CURTOS
TIPOS = {"guru", "saida", "erro", "texto", "console", "python"}
_CERCA = re.compile(r"^```(.*)$")
_CODIGO = re.compile(r"^\[codigo de saida: (\d+)\]$")


class Trecho:
    def __init__(self, documento, linha, tipo, arquivo, texto):
        self.documento = documento
        self.linha = linha
        self.tipo = tipo
        self.arquivo = arquivo
        self.texto = texto
        self.saida = None  # Trecho "saida" que vem logo depois
        self.erro = None  # Trecho "erro" que vem logo depois

    @property
    def nome(self):
        return f"{self.documento}:{self.linha}"


def ler_trechos(documento):
    caminho = os.path.join(RAIZ, "docs", documento)
    with open(caminho, encoding="utf-8") as f:
        linhas = f.read().split("\n")
    trechos, aberto, corpo = [], None, []
    for numero, linha in enumerate(linhas, 1):
        cerca = _CERCA.match(linha)
        if cerca and aberto is None:
            partes = cerca.group(1).split()
            assert partes, f"{documento}:{numero}: trecho sem tipo"
            tipo, arquivo = partes[0], None
            assert tipo in TIPOS, f"{documento}:{numero}: tipo desconhecido '{tipo}'"
            for extra in partes[1:]:
                chave, _, valor = extra.partition("=")
                assert chave == "arquivo" and valor, f"{documento}:{numero}: '{extra}'"
                arquivo = valor
            aberto, corpo = (numero, tipo, arquivo), []
        elif cerca:
            assert cerca.group(1) == "", f"{documento}:{numero}: cerca dentro de trecho"
            numero_inicial, tipo, arquivo = aberto
            texto = "\n".join(corpo) + ("\n" if corpo else "")
            trechos.append(Trecho(documento, numero_inicial, tipo, arquivo, texto))
            aberto = None
        elif aberto is not None:
            corpo.append(linha)
    assert aberto is None, f"{documento}: trecho sem fechamento"
    # liga cada programa ao que se espera dele
    for posicao, trecho in enumerate(trechos):
        if trecho.tipo not in ("guru", "python") or trecho.arquivo:
            continue
        seguintes = trechos[posicao + 1 : posicao + 3]
        for seguinte in seguintes:
            if seguinte.tipo == "saida" and trecho.saida is None and not trecho.erro:
                trecho.saida = seguinte
            elif seguinte.tipo == "erro" and trecho.erro is None:
                trecho.erro = seguinte
            else:
                break
    return trechos


TRECHOS = {documento: ler_trechos(documento) for documento in TODOS}
PROGRAMAS = [
    t for doc in TODOS for t in TRECHOS[doc] if t.tipo == "guru" and not t.arquivo
]


def rodar(funcao):
    """(saida, mensagem de erro, linha, codigo de saida, saida de erro)."""
    texto, erros = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(texto), contextlib.redirect_stderr(erros):
            maquina = funcao()
    except GuruDevError as erro:
        return texto.getvalue(), str(erro), erro.linha, None, erros.getvalue()
    return texto.getvalue(), None, None, maquina.codigo_saida, erros.getvalue()


def no_interpretador(fonte):
    arvore, erros = parse_com_erros(fonte)
    assert arvore is not None and not erros, erros

    def executar():
        interp = Interpreter(permissoes=Permissoes.nenhuma())
        interp.definir_arquivo_principal("trecho.guru")
        return interp.interpretar(arvore)

    return arvore, rodar(executar)


def esperado_de(trecho):
    """(saida, mensagem, linha) que o documento promete para o programa."""
    saida = trecho.saida.texto if trecho.saida else ""
    if not trecho.erro:
        return saida, None, None
    linhas = trecho.erro.texto.rstrip("\n").split("\n")
    mensagem, linha = linhas[0], None
    if len(linhas) > 1:
        achado = re.match(r"^linha (\d+)$", linhas[1])
        assert achado, f"{trecho.erro.nome}: a segunda linha deve ser 'linha N'"
        linha = int(achado.group(1))
    return saida, mensagem, linha


# ---------------------------------------------------------------- estrutura


@pytest.mark.parametrize("documento", TODOS)
def test_todo_trecho_tem_tipo_executavel_e_resultado(documento):
    trechos = TRECHOS[documento]
    assert len(trechos) >= 20
    usados = set()
    for trecho in trechos:
        if trecho.tipo in ("guru", "python") and not trecho.arquivo:
            assert trecho.saida or trecho.erro, f"{trecho.nome}: falta saida ou erro"
            usados.update(id(x) for x in (trecho.saida, trecho.erro) if x)
        if trecho.tipo == "texto":
            assert trecho.arquivo, f"{trecho.nome}: texto so como arquivo de dados"
    soltos = [
        t.nome for t in trechos if t.tipo in ("saida", "erro") and id(t) not in usados
    ]
    assert soltos == [], f"saida ou erro sem programa antes: {soltos}"


# ---------------------------------------------------------------- programas


@pytest.mark.parametrize("trecho", PROGRAMAS, ids=[t.nome for t in PROGRAMAS])
def test_programa_do_documento(trecho, capsys):
    _, obtido = no_interpretador(trecho.texto)
    saida, mensagem, linha = esperado_de(trecho)
    assert obtido[0] == saida
    assert obtido[1] == mensagem
    if trecho.erro and linha is not None:
        assert obtido[2] == linha
    if not trecho.erro:
        assert obtido[3] is None


def test_programas_dos_documentos_rodam_iguais_na_gvm():
    """Os trechos entram no teste diferencial: o interpretador e o gabarito."""
    iguais, recusados = 0, []
    for trecho in PROGRAMAS:
        arvore, gabarito = no_interpretador(trecho.texto)
        try:
            programa = desserializar(serializar(compilar(arvore, "trecho.guru")))
        except GuruDevError as erro:
            recusados.append((trecho.nome, str(erro)))
            continue
        obtido = rodar(lambda: GVM(permissoes=Permissoes.nenhuma()).executar(programa))
        assert obtido == gabarito, trecho.nome
        iguais += 1
    assert iguais + len(recusados) == len(PROGRAMAS)
    assert iguais >= 35, (iguais, len(recusados))
    motivos = (
        "classe",
        "importar",
        "super",
        "tentar/capturar",
        "compensacao",
        "paralelo",
        "subescrita",
    )
    for nome, mensagem in recusados:
        assert any(m in mensagem for m in motivos), (nome, mensagem)


# ---------------------------------------------------------------- arquivos e comandos


def _comandos(trecho):
    """[(comando, saida esperada, codigo)] de um trecho console."""
    comandos = []
    for linha in trecho.texto.rstrip("\n").split("\n"):
        if linha.startswith("$ "):
            comandos.append([linha[2:], [], 0])
            continue
        assert comandos, f"{trecho.nome}: saida antes do primeiro comando"
        codigo = _CODIGO.match(linha)
        if codigo:
            comandos[-1][2] = int(codigo.group(1))
        else:
            comandos[-1][1].append(linha)
    return [(c, "".join(linha + "\n" for linha in s), k) for c, s, k in comandos]


def _executar_comando(comando, pasta):
    partes = shlex.split(comando)
    if partes[0] == "cat":
        with open(os.path.join(pasta, partes[1]), encoding="utf-8") as f:
            return f.read(), 0
    assert partes[0] == "gurudev", f"comando fora do previsto: {comando}"
    desvios = {}
    while len(partes) > 2 and partes[-2] in ("<", "2>"):
        assert os.sep not in partes[-1] and ".." not in partes[-1], comando
        desvios[partes[-2]] = os.path.join(pasta, partes[-1])
        partes = partes[:-2]
    with contextlib.ExitStack() as abertos:
        entrada, erros = subprocess.DEVNULL, subprocess.PIPE
        if "<" in desvios:
            entrada = abertos.enter_context(open(desvios["<"], "rb"))
        if "2>" in desvios:
            erros = abertos.enter_context(open(desvios["2>"], "wb"))
        r = subprocess.run(
            [sys.executable, "-m", "gurudev.cli", *partes[1:]],
            cwd=pasta,
            stdin=entrada,
            stdout=subprocess.PIPE,
            stderr=erros,
            text=True,
            encoding="utf-8",
            timeout=120,
            env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
        )
    return r.stdout, r.returncode


@pytest.mark.parametrize("documento", TODOS)
def test_arquivos_e_comandos_do_documento(documento, tmp_path):
    pasta = str(tmp_path)
    arquivos, executados, citados = {}, 0, ""
    for trecho in TRECHOS[documento]:
        if trecho.arquivo:
            assert os.sep not in trecho.arquivo and ".." not in trecho.arquivo
            with open(
                os.path.join(pasta, trecho.arquivo), "w", encoding="utf-8", newline="\n"
            ) as f:
                f.write(trecho.texto)
            arquivos[trecho.arquivo] = trecho
        elif trecho.tipo == "console":
            for comando, saida, codigo in _comandos(trecho):
                obtido, retorno = _executar_comando(comando, pasta)
                assert obtido == saida, f"{trecho.nome}: $ {comando}"
                assert retorno == codigo, f"{trecho.nome}: $ {comando}"
                executados += 1
                citados += " " + comando
        elif trecho.tipo == "python":
            r = subprocess.run(
                [sys.executable, "-c", trecho.texto],
                cwd=pasta,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=120,
                env={**os.environ, "PYTHONPATH": RAIZ, "PYTHONIOENCODING": "utf-8"},
            )
            assert r.returncode == 0, f"{trecho.nome}: {r.stderr}"
            assert r.stdout == trecho.saida.texto, trecho.nome
            executados += 1
    assert executados >= 5
    # todo arquivo mostrado e usado: por um comando ou por outro arquivo usado
    conteudo = citados + " ".join(t.texto for t in arquivos.values())
    for nome in arquivos:
        assert nome in conteudo, f"{documento}: o arquivo {nome} nao e usado"


def test_sintaxe_em_ingles_tem_os_mesmos_programas_e_comandos():
    """A traducao muda o texto; os trechos executados sao os do original."""
    original, traducao = TRECHOS["SINTAXE.md"], TRECHOS["SINTAXE_EN.md"]
    assert [(t.tipo, t.arquivo, t.texto) for t in traducao] == [
        (t.tipo, t.arquivo, t.texto) for t in original
    ]


# ---------------------------------------------------------------- cobertura


def _texto(documento):
    with open(os.path.join(RAIZ, "docs", documento), encoding="utf-8") as f:
        return f.read()


def test_referencia_cita_toda_funcao_e_todo_metodo_nativo():
    from gurudev.nativas import ArrayMethods, Builtins, ObjectMethods, StringMethods
    from gurudev.sistema import NOMES_SISTEMA

    referencia = _texto("REFERENCIA_LINGUAGEM.md")
    nomes = set(Builtins.registro()) | set(NOMES_SISTEMA)
    for classe in (StringMethods, ArrayMethods, ObjectMethods):
        nomes |= set(classe._METHODS)
    faltando = sorted(n for n in nomes if f"`{n}" not in referencia)
    assert faltando == []


def test_referencia_cita_todos_os_valores_dos_eixos_e_opcoes_da_cli():
    from gurudev import cli
    from gurudev import gurumatrix as gm

    referencia = _texto("REFERENCIA_LINGUAGEM.md")
    rotulos = gm.EIXO_I + gm.EIXO_J + gm.EIXO_K + gm.EIXO_T + gm.NIVEIS_ANOTACAO
    faltando = sorted(r for r in rotulos if f"`{r}`" not in referencia)
    assert faltando == []
    opcoes = set(cli._RUN_COM_VALOR + cli._RUN_SEM_VALOR) | {
        "--json",
        "--celula",
        "--plano",
        "--saida",
        "--autoria",
        "--rastro",
        "--max-passos",
    }
    faltando = sorted(o for o in opcoes if f"`{o}" not in referencia)
    assert faltando == []
    for comando in ("run", "check", "matriz", "compilar", "executar", "repl", "test"):
        assert f"`gurudev {comando}" in referencia, comando


# ---------------------------------------------------------------- rastreabilidade

_SITUACOES = ("IMPLEMENTADO", "PARCIAL", "SÓ DOCUMENTADO")
_ONDE = re.compile(r"`([\w/]+\.py):(\d+)` \(`([^`]+)`\)")
_TESTE = re.compile(r"`(tests/\w+\.py)::(\w+)`")


def _linhas_da_rastreabilidade():
    linhas = []
    for linha in _texto("RASTREABILIDADE.md").split("\n"):
        campos = [c.strip() for c in linha.strip().strip("|").split("|")]
        if len(campos) == 5 and campos[1] in _SITUACOES:
            linhas.append(campos)
    return linhas


def test_rastreabilidade_cobre_os_conceitos_pedidos():
    conceitos = " ".join(c[0].lower() for c in _linhas_da_rastreabilidade())
    for termo in (
        "categorias",
        "claves",
        "níveis",
        "tempos",
        "paradigmas",
        "seis relações semânticas",
        "casos gramaticais",
        "série",
        "paralelo",
        "compensação",
        "interoperabilidade",
        "tipos multimodais",
        "axiomas de peirce",
    ):
        assert termo in conceitos, termo


def test_rastreabilidade_cita_codigo_e_teste_que_existem():
    conferidos = 0
    for conceito, situacao, onde, testes, _ in _linhas_da_rastreabilidade():
        lugares = _ONDE.findall(onde)
        citados = _TESTE.findall(testes)
        if situacao == "IMPLEMENTADO":
            assert lugares and citados, conceito
        for arquivo, numero, trecho in lugares:
            with open(os.path.join(RAIZ, arquivo), encoding="utf-8") as f:
                fonte = f.read().split("\n")
            assert trecho in fonte[int(numero) - 1], (conceito, arquivo, numero)
            conferidos += 1
        for arquivo, nome in citados:
            with open(os.path.join(RAIZ, arquivo), encoding="utf-8") as f:
                assert re.search(rf"^\s*def {nome}\(", f.read(), re.M), (conceito, nome)
            conferidos += 1
    assert conferidos >= 60


def test_rastreabilidade_nao_declara_pronto_o_que_so_esta_documentado():
    situacao = {c[0]: c[1] for c in _linhas_da_rastreabilidade()}
    assert situacao["Axiomas de Peirce"] == "SÓ DOCUMENTADO"
    assert situacao["Execução em paralelo"] == "PARCIAL"
    multimodais = [s for c, s in situacao.items() if c.startswith("Tipos multimodais")]
    assert multimodais == ["SÓ DOCUMENTADO"]
    relacoes = [s for c, s in situacao.items() if c.startswith("Seis relações")]
    assert relacoes == ["PARCIAL"]
