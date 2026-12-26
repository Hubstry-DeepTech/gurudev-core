"""
GuruDev — arquivo .gurub (GuruByte v0.1.1, forma de texto UTF-8).

    [HEADER]      assinatura do formato, versao, codificacao, compilador, fonte
    [CONTEXT]     GuruMatrix: paradigmas (eixo l) e coordenadas dos blocos
    [CONSTANTS]   literais e nomes
    [CODEBLOCKS]  blocos de instrucoes; cada instrucao com linha e coordenada
    [FOOTER]      Authorship e SHA-256

Os indices dos eixos contam a partir de 1; eixo ausente e `-`.

O SHA-256 cobre todos os bytes do arquivo que vem antes da linha `SHA-256:`.
Ele confere a integridade do arquivo (corte, edicao acidental), nao a
autoria: quem altera o arquivo pode recalcular o valor. `Authorship` e um
texto informado por quem compila; nada o comprova.

O carregador trata o arquivo como entrada nao confiavel. Le texto, linha a
linha, com gramatica fechada; nao usa pickle, eval nem exec; e so devolve o
programa depois que `ir.verificar` conferiu operandos, saltos e pilha.
"""

import hashlib
import json
import os
import re
import secrets
import stat

from . import gurumatrix as _gm
from . import ir
from .erros import GuruDevError

EXTENSAO = ".gurub"
ASSINATURA = "GURU"
CODIFICACAO = "UTF-8"
MAX_BYTES = 16 * 1024 * 1024
MAX_LINHA = 4 * 1024 * 1024
MAX_DIGITOS = 4000

_SECOES = ("[HEADER]", "[CONTEXT]", "[CONSTANTS]", "[CODEBLOCKS]", "[FOOTER]")
_ROTULOS_DOS_EIXOS = ("ontology", "clave", "hermeneutics", "time")


class ErroDeGurub(GuruDevError):
    """Arquivo .gurub recusado pelo carregador."""

    def __init__(self, mensagem, linha_do_arquivo=None):
        onde = f" (linha {linha_do_arquivo} do .gurub)" if linha_do_arquivo else ""
        super().__init__(f"arquivo .gurub invalido: {mensagem}{onde}")
        self.linha_do_arquivo = linha_do_arquivo


# ------------------------------------------------------------------ escrita


def _texto(valor):
    """Texto como literal JSON de uma linha; escapa o que nao cabe em UTF-8."""
    literal = json.dumps(valor, ensure_ascii=False)
    try:
        literal.encode("utf-8")
    except UnicodeEncodeError:
        literal = json.dumps(valor, ensure_ascii=True)
    return literal


def _constante(valor):
    if valor is None:
        return "null"
    if isinstance(valor, bool):
        return "bool true" if valor else "bool false"
    if isinstance(valor, int):
        texto = str(valor)
        if len(texto) > MAX_DIGITOS:
            raise ValueError("inteiro longo demais")
        return f"int {texto}"
    if isinstance(valor, float):
        return f"float {valor!r}"
    return f"str {_texto(valor)}"


def _ref(letra, indice):
    return "-" if indice is None else f"{letra}{indice + 1:04d}"


def _operando(tipo, valor):
    if tipo in ("K", "S", "S?"):
        return _ref("K", valor)
    if tipo == "B":
        return _ref("B", valor)
    if tipo == "C":
        return _ref("C", valor)
    if tipo == "T":
        return f"@{valor + 1}"
    if tipo == "X":
        return "-" if valor is None else valor
    return str(valor)


def _linha_da_coordenada(programa, numero, coord):
    eixos = " ".join(
        f"{eixo}={'-' if valor is None else valor}"
        for eixo, valor in zip(_gm.EIXOS, coord.indices)
    )
    rotulos = programa.rotulos_da_coordenada(numero)
    nomes = " ".join(
        f"{nome}={'-' if rotulo is None else rotulo}"
        for nome, rotulo in zip(_ROTULOS_DOS_EIXOS, rotulos)
    )
    notas = " ".join(f"{chave}={valor}" for chave, valor in coord.anotacoes) or "-"
    return f"{_ref('C', numero)}: {eixos} | L{coord.linha} | {nomes} | {notas}"


def serializar(programa):
    """ProgramaIR -> bytes do arquivo .gurub."""
    ir.verificar(programa)
    try:
        linhas = [
            "[HEADER]",
            f"Signature: {ASSINATURA}",
            f"Version: {ir.VERSAO_FORMATO}",
            f"Encoding: {CODIFICACAO}",
            f"Compiler: {_texto(programa.compilador)}",
            f"Source: {_texto(programa.fonte)}",
            "[CONTEXT]",
            "MatrixVersion: GuruMatrix[5D]",
            f"Paradigms: {len(programa.paradigmas)}",
        ]
        for numero, rotulo in enumerate(programa.paradigmas):
            linhas.append(f"{_ref('P', numero)}: {_texto(rotulo)}")
        linhas.append(f"Coordinates: {len(programa.coordenadas)}")
        for numero, coord in enumerate(programa.coordenadas):
            linhas.append(_linha_da_coordenada(programa, numero, coord))
        linhas.append("[CONSTANTS]")
        linhas.append(f"Count: {len(programa.constantes)}")
        for numero, valor in enumerate(programa.constantes):
            linhas.append(f"{_ref('K', numero)}: {_constante(valor)}")
        linhas.append("[CODEBLOCKS]")
        linhas.append(f"Count: {len(programa.blocos)}")
        for numero, bloco in enumerate(programa.blocos):
            cabecalho = f"BLOCK {numero + 1:04d}: {bloco.tipo}"
            if bloco.tipo == ir.TIPO_FUNCAO:
                cabecalho += (
                    f" name={_ref('K', bloco.nome)} return={_ref('K', bloco.retorno)}"
                    f" params={len(bloco.parametros)}"
                )
            cabecalho += f" instrs={len(bloco.instrucoes)}"
            linhas.append(cabecalho)
            for parametro in bloco.parametros:
                linhas.append(
                    f"  PARAM: {_ref('K', parametro.nome)} "
                    f"type={_ref('K', parametro.tipo)} "
                    f"default={_ref('B', parametro.padrao)}"
                )
            for instr in bloco.instrucoes:
                operandos = "".join(
                    " " + _operando(tipo, valor)
                    for tipo, valor in zip(ir.OPCODES[instr.op], instr.args)
                )
                marca = "H" if instr.herdada else "L"
                linhas.append(
                    f"  INSTR: {instr.op}{operandos} | {marca}{instr.linha} "
                    f"{_ref('C', instr.coord)}"
                )
        linhas.append("[FOOTER]")
        autoria = "-" if programa.autoria is None else _texto(programa.autoria)
        linhas.append(f"Authorship: {autoria}")
        corpo = ("\n".join(linhas) + "\n").encode("utf-8")
    except (UnicodeEncodeError, ValueError):
        raise GuruDevError(
            "compilar: o programa tem texto ou numero sem representacao no .gurub"
        ) from None
    resumo = hashlib.sha256(corpo).hexdigest()
    dados = corpo + f"SHA-256: {resumo}\n".encode("ascii")
    # Os mesmos limites do carregador: o que sai daqui tem de poder ser lido.
    if any(len(linha) > MAX_LINHA for linha in linhas):
        raise GuruDevError(
            f"compilar: o programa gera uma linha com mais de {MAX_LINHA} caracteres"
        )
    if len(dados) > MAX_BYTES:
        raise GuruDevError(
            f"compilar: o programa gera um .gurub com mais de {MAX_BYTES} bytes"
        )
    return dados


def gravar(programa, caminho):
    """Grava o .gurub de forma atomica; devolve os bytes escritos.

    Os dados vao para um arquivo temporario na mesma pasta, que so entao toma
    o lugar do destino. Uma interrupcao nunca deixa um arquivo pela metade.
    """
    dados = serializar(programa)
    desserializar(dados)  # so grava o que o proprio carregador aceita
    caminho = os.fspath(caminho)
    temporario = f"{caminho}.{secrets.token_hex(8)}.tmp"
    try:
        try:
            with open(temporario, "xb") as f:
                f.write(dados)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporario, caminho)
        except BaseException:
            try:
                os.unlink(temporario)
            except OSError:
                pass
            raise
    except OSError:
        raise GuruDevError(f"compilar: nao foi possivel gravar '{caminho}'") from None
    return dados


def invalidar(caminho):
    """Remove o .gurub de uma compilacao anterior; devolve se removeu.

    So apaga arquivo com extensao .gurub e com o cabecalho do formato, para
    nunca destruir outro arquivo indicado por engano. Levanta GuruDevError se
    o arquivo pode ser um .gurub antigo e nao foi possivel conferir ou remover.
    """
    caminho = os.fspath(caminho)
    if not caminho.endswith(EXTENSAO):
        return False
    inicio = f"[HEADER]\nSignature: {ASSINATURA}\n".encode("ascii")
    try:
        if not stat.S_ISREG(os.stat(caminho).st_mode):
            return False
        with open(caminho, "rb") as f:
            if f.read(len(inicio)) != inicio:
                return False
        os.unlink(caminho)
    except (FileNotFoundError, NotADirectoryError):
        return False  # nao ha artefato antigo
    except OSError:
        raise GuruDevError(f"compilar: nao foi possivel remover '{caminho}'") from None
    return True


# ------------------------------------------------------------------ leitura

_RE_REF = {
    letra: re.compile(rf"{letra}([0-9]{{4,7}})\Z") for letra in ("K", "B", "C", "P")
}
_RE_NATURAL = re.compile(r"(0|[1-9][0-9]{0,8})\Z")
_RE_INT = re.compile(r"-?(0|[1-9][0-9]*)\Z")
_RE_FLOAT = re.compile(r"(-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?|-?inf|nan)\Z")
_RE_HEX = re.compile(r"[0-9a-f]{64}\Z")
_RE_INSTR = re.compile(
    r"  INSTR: ([A-Z_]+)((?: [^ |]+)*) \| ([LH])([0-9]{1,9}) (\S+)\Z"
)
_RE_BLOCO = re.compile(r"BLOCK ([0-9]{4,7}): ([A-Z]+)((?: [a-z]+=\S+)*)\Z")
_RE_PARAM = re.compile(r"  PARAM: (\S+) type=(\S+) default=(\S+)\Z")
_RE_COORD = re.compile(
    r"(C[0-9]{4,7}): i=(\S+) j=(\S+) k=(\S+) t=(\S+) l=(\S+) \| L([0-9]{1,9}) \| "
    r"ontology=(\S+) clave=(\S+) hermeneutics=(\S+) time=(\S+) \| (.+)\Z"
)


class _Leitor:
    def __init__(self, linhas):
        self.linhas = linhas
        self.pos = 0

    @property
    def numero(self):
        return self.pos + 1

    def erro(self, mensagem, recuo=0):
        return ErroDeGurub(mensagem, self.numero - recuo)

    def proxima(self):
        if self.pos >= len(self.linhas):
            raise ErroDeGurub("o arquivo termina antes do fim esperado")
        linha = self.linhas[self.pos]
        self.pos += 1
        return linha

    def exata(self, esperado):
        linha = self.proxima()
        if linha != esperado:
            raise self.erro(f"esperado '{esperado}'", 1)

    def campo(self, nome):
        linha = self.proxima()
        prefixo = nome + ": "
        if not linha.startswith(prefixo):
            raise self.erro(f"esperado o campo '{nome}'", 1)
        return linha[len(prefixo) :]

    def natural(self, nome, maximo):
        texto = self.campo(nome)
        if not _RE_NATURAL.match(texto) or int(texto) > maximo:
            raise self.erro(f"'{nome}' deve ser um inteiro de 0 a {maximo}", 1)
        return int(texto)

    def texto_json(self, bruto, o_que):
        if len(bruto) < 2 or bruto[0] != '"' or bruto[-1] != '"':
            raise self.erro(f"{o_que}: esperado texto entre aspas", 1)
        try:
            valor = json.loads(bruto)
        except ValueError:
            valor = None
        if not isinstance(valor, str):
            raise self.erro(f"{o_que}: texto malformado", 1)
        return valor

    def ref(self, letra, bruto, opcional=False):
        if bruto == "-":
            if opcional:
                return None
            raise self.erro(f"referencia {letra} ausente", 1)
        achado = _RE_REF[letra].match(bruto)
        if not achado or int(achado.group(1)) < 1:
            raise self.erro(f"referencia invalida: '{bruto}'", 1)
        return int(achado.group(1)) - 1


def _ler_constante(leitor, bruto):
    if bruto == "null":
        return None
    if bruto == "bool true":
        return True
    if bruto == "bool false":
        return False
    tipo, _, resto = bruto.partition(" ")
    if tipo == "int":
        if not _RE_INT.match(resto) or len(resto) > MAX_DIGITOS:
            raise leitor.erro("constante inteira malformada", 1)
        return int(resto)
    if tipo == "float":
        if not _RE_FLOAT.match(resto) or len(resto) > 400:
            raise leitor.erro("constante decimal malformada", 1)
        return float(resto)
    if tipo == "str":
        return leitor.texto_json(resto, "constante de texto")
    raise leitor.erro("tipo de constante desconhecido", 1)


def _ler_operando(leitor, tipo, bruto):
    if tipo in ("K", "S"):
        return leitor.ref("K", bruto)
    if tipo == "S?":
        return leitor.ref("K", bruto, opcional=True)
    if tipo == "B":
        return leitor.ref("B", bruto)
    if tipo == "C":
        return leitor.ref("C", bruto)
    if tipo == "T":
        if not bruto.startswith("@") or not _RE_NATURAL.match(bruto[1:]):
            raise leitor.erro(f"alvo de salto invalido: '{bruto}'", 1)
        if int(bruto[1:]) < 1:
            raise leitor.erro("alvo de salto invalido: '@0'", 1)
        return int(bruto[1:]) - 1
    if tipo == "X":
        if bruto == "-":
            return None
        if bruto not in ir.CASOS:
            raise leitor.erro(f"caso gramatical desconhecido: '{bruto}'", 1)
        return bruto
    if not _RE_NATURAL.match(bruto):
        raise leitor.erro(f"operando invalido: '{bruto}'", 1)
    return int(bruto)


def _ler_eixo(leitor, bruto):
    if bruto == "-":
        return None
    if not _RE_NATURAL.match(bruto) or int(bruto) < 1:
        raise leitor.erro(f"indice de eixo invalido: '{bruto}'", 1)
    return int(bruto)


def _ler_contexto(leitor, programa):
    leitor.exata("MatrixVersion: GuruMatrix[5D]")
    quantidade = leitor.natural("Paradigms", ir.MAX_PARADIGMAS)
    paradigmas = []
    for numero in range(quantidade):
        nome, sep, bruto = leitor.proxima().partition(": ")
        if not sep or leitor.ref("P", nome) != numero:
            raise leitor.erro("paradigma fora de ordem", 1)
        paradigmas.append(leitor.texto_json(bruto, "paradigma"))
    programa.paradigmas = tuple(paradigmas)
    quantidade = leitor.natural("Coordinates", ir.MAX_COORDENADAS)
    declarados = []
    for numero in range(quantidade):
        achado = _RE_COORD.match(leitor.proxima())
        if not achado or leitor.ref("C", achado.group(1)) != numero:
            raise leitor.erro("coordenada malformada ou fora de ordem", 1)
        indices = tuple(_ler_eixo(leitor, achado.group(g)) for g in range(2, 7))
        anotacoes = []
        if achado.group(12) != "-":
            for par in achado.group(12).split(" "):
                chave, sep, valor = par.partition("=")
                if not sep:
                    raise leitor.erro("anotacao malformada", 1)
                anotacoes.append((chave, valor))
        programa.coordenadas.append(
            ir.CoordenadaIR(indices, int(achado.group(7)), tuple(anotacoes))
        )
        rotulos = tuple(
            None if achado.group(g) == "-" else achado.group(g) for g in range(8, 12)
        )
        declarados.append((leitor.numero - 1, rotulos))
    return declarados


def _ler_blocos(leitor, programa):
    quantidade = leitor.natural("Count", ir.MAX_BLOCOS)
    total = 0
    for numero in range(quantidade):
        achado = _RE_BLOCO.match(leitor.proxima())
        if not achado or int(achado.group(1)) != numero + 1:
            raise leitor.erro("cabecalho de bloco malformado ou fora de ordem", 1)
        tipo = achado.group(2)
        if tipo not in ir.TIPOS_DE_BLOCO:
            raise leitor.erro(f"tipo de bloco desconhecido: '{tipo}'", 1)
        campos = {}
        for par in achado.group(3).split():
            chave, _, valor = par.partition("=")
            if chave in campos:
                raise leitor.erro(f"campo repetido no bloco: '{chave}'", 1)
            campos[chave] = valor
        esperados = {"instrs"}
        if tipo == ir.TIPO_FUNCAO:
            esperados |= {"name", "return", "params"}
        if set(campos) != esperados:
            raise leitor.erro("campos do bloco nao conferem com o tipo", 1)
        bloco = ir.BlocoIR(tipo=tipo)
        parametros = 0
        if tipo == ir.TIPO_FUNCAO:
            bloco.nome = leitor.ref("K", campos["name"])
            bloco.retorno = leitor.ref("K", campos["return"], opcional=True)
            if not _RE_NATURAL.match(campos["params"]):
                raise leitor.erro("quantidade de parametros invalida", 1)
            parametros = int(campos["params"])
            if parametros > ir.MAX_PARAMETROS:
                raise leitor.erro("parametros demais", 1)
        if not _RE_NATURAL.match(campos["instrs"]):
            raise leitor.erro("quantidade de instrucoes invalida", 1)
        instrucoes = int(campos["instrs"])
        total += instrucoes
        if instrucoes > ir.MAX_INSTRUCOES_POR_BLOCO or total > ir.MAX_INSTRUCOES:
            raise leitor.erro("instrucoes demais", 1)
        for _ in range(parametros):
            achado = _RE_PARAM.match(leitor.proxima())
            if not achado:
                raise leitor.erro("parametro malformado", 1)
            bloco.parametros.append(
                ir.ParametroIR(
                    leitor.ref("K", achado.group(1)),
                    leitor.ref("K", achado.group(2), opcional=True),
                    leitor.ref("B", achado.group(3), opcional=True),
                )
            )
        for _ in range(instrucoes):
            achado = _RE_INSTR.match(leitor.proxima())
            if not achado:
                raise leitor.erro("instrucao malformada", 1)
            op = achado.group(1)
            assinatura = ir.OPCODES.get(op)
            if assinatura is None:
                if op in ir.OPCODES_RESERVADOS:
                    raise leitor.erro(
                        f"opcode {op} esta reservado e nao e executado pela GVM v0.1",
                        1,
                    )
                raise leitor.erro(f"opcode desconhecido: '{op}'", 1)
            brutos = achado.group(2).split()
            if len(brutos) != len(assinatura):
                raise leitor.erro(f"{op} espera {len(assinatura)} operando(s)", 1)
            args = tuple(
                _ler_operando(leitor, tipo, bruto)
                for tipo, bruto in zip(assinatura, brutos)
            )
            bloco.instrucoes.append(
                ir.Instrucao(
                    op,
                    args,
                    int(achado.group(4)),
                    achado.group(3) == "H",
                    leitor.ref("C", achado.group(5), opcional=True),
                )
            )
        programa.blocos.append(bloco)


def desserializar(dados):
    """bytes de um .gurub -> ProgramaIR verificado. Levanta ErroDeGurub."""
    if not isinstance(dados, (bytes, bytearray)):
        raise ErroDeGurub("esperados bytes")
    if len(dados) > MAX_BYTES:
        raise ErroDeGurub(f"arquivo com mais de {MAX_BYTES} bytes")
    try:
        texto = bytes(dados).decode("utf-8")
    except UnicodeDecodeError:
        raise ErroDeGurub("o arquivo nao esta em UTF-8") from None
    if not texto.endswith("\n"):
        raise ErroDeGurub("o arquivo esta cortado: falta a quebra de linha final")
    linhas = texto[:-1].split("\n")
    for numero, linha in enumerate(linhas, 1):
        if len(linha) > MAX_LINHA:
            raise ErroDeGurub("linha longa demais", numero)
        if "\r" in linha:
            raise ErroDeGurub(
                "quebra de linha CRLF: o arquivo foi alterado depois de compilado",
                numero,
            )
    # Integridade primeiro: a ultima linha traz o SHA-256 de todo o resto.
    ultima = linhas[-1]
    if not ultima.startswith("SHA-256: ") or not _RE_HEX.match(ultima[9:]):
        raise ErroDeGurub("falta a linha SHA-256 no fim do arquivo", len(linhas))
    corpo = ("\n".join(linhas[:-1]) + "\n").encode("utf-8")
    if hashlib.sha256(corpo).hexdigest() != ultima[9:]:
        raise ErroDeGurub(
            "o SHA-256 nao confere: o arquivo foi alterado ou esta corrompido"
        )

    leitor = _Leitor(linhas)
    programa = ir.ProgramaIR()
    try:
        leitor.exata("[HEADER]")
        if leitor.campo("Signature") != ASSINATURA:
            raise leitor.erro(f"Signature deve ser {ASSINATURA}", 1)
        versao = leitor.campo("Version")
        if versao != ir.VERSAO_FORMATO:
            raise leitor.erro(
                f"versao '{versao}' nao suportada; esta GVM le a {ir.VERSAO_FORMATO}",
                1,
            )
        if leitor.campo("Encoding") != CODIFICACAO:
            raise leitor.erro(f"Encoding deve ser {CODIFICACAO}", 1)
        programa.compilador = leitor.texto_json(leitor.campo("Compiler"), "Compiler")
        programa.fonte = leitor.texto_json(leitor.campo("Source"), "Source")
        leitor.exata("[CONTEXT]")
        declarados = _ler_contexto(leitor, programa)
        leitor.exata("[CONSTANTS]")
        quantidade = leitor.natural("Count", ir.MAX_CONSTANTES)
        for numero in range(quantidade):
            nome, sep, bruto = leitor.proxima().partition(": ")
            if not sep or leitor.ref("K", nome) != numero:
                raise leitor.erro("constante fora de ordem", 1)
            programa.constantes.append(_ler_constante(leitor, bruto))
        leitor.exata("[CODEBLOCKS]")
        _ler_blocos(leitor, programa)
        leitor.exata("[FOOTER]")
        autoria = leitor.campo("Authorship")
        if autoria != "-":
            programa.autoria = leitor.texto_json(autoria, "Authorship")
        if leitor.pos != len(linhas) - 1:
            raise leitor.erro("conteudo inesperado antes do SHA-256")
        ir.verificar(programa)
        # Os rotulos escritos ao lado dos indices tem de dizer a mesma coisa.
        for numero, (linha, rotulos) in enumerate(declarados):
            if programa.rotulos_da_coordenada(numero)[:4] != rotulos:
                raise ErroDeGurub("rotulo de eixo nao confere com o indice", linha)
    except ErroDeGurub:
        raise
    except GuruDevError as erro:
        raise ErroDeGurub(str(erro).replace("programa compilado invalido: ", ""))
    except (ValueError, OverflowError, RecursionError, MemoryError):
        raise ErroDeGurub("conteudo malformado", leitor.numero - 1) from None
    return programa


def carregar(caminho):
    """Le e valida um arquivo .gurub."""
    try:
        if os.path.getsize(caminho) > MAX_BYTES:
            raise ErroDeGurub(f"arquivo com mais de {MAX_BYTES} bytes")
        with open(caminho, "rb") as f:
            dados = f.read(MAX_BYTES + 1)
    except OSError:
        raise GuruDevError(f"executar: nao foi possivel ler '{caminho}'") from None
    return desserializar(dados)
