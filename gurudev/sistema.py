"""
GuruDev — acesso ao sistema: arquivos, argumentos e codigo de saida.

Estas funcoes dependem de quem executa o programa, por isso nao ficam no
registro fixo de `nativas.py`: cada interpretador (ou GVM) recebe as suas,
ligadas a um objeto `Sistema`.

Permissoes
----------
Quando a linguagem e usada embutida em outro sistema (`Interpreter()` criado
direto pelo codigo hospedeiro), o programa GuruDev nao le, nao grava e nao
importa arquivos: e preciso passar `Permissoes` explicitas. A linha de
comando (`gurudev run`) concede as tres, porque ali quem executa o programa e
o proprio usuario.

`raiz`, quando informada, limita leitura, gravacao e importacao aos caminhos
dentro dessa pasta (depois de resolvidos links e `..`).

Isto restringe a superficie, mas NAO e um sandbox: codigo de terceiros deve
rodar tambem com isolamento do sistema operacional.
"""

import os

from .erros import GuruDevError, SaidaPrograma
from .nativas import _assinatura

# Limite de leitura: evita carregar por engano um arquivo enorme na memoria.
MAX_BYTES_LEITURA = 64 * 1024 * 1024


class Permissoes:
    """O que um programa GuruDev pode fazer fora da memoria."""

    __slots__ = ("ler", "gravar", "importar", "raiz")

    def __init__(self, ler=False, gravar=False, importar=False, raiz=None):
        self.ler = bool(ler)
        self.gravar = bool(gravar)
        self.importar = bool(importar)
        self.raiz = os.path.realpath(raiz) if raiz else None

    @classmethod
    def todas(cls, raiz=None):
        """Leitura, gravacao e importacao (uso pela linha de comando)."""
        return cls(ler=True, gravar=True, importar=True, raiz=raiz)

    @classmethod
    def nenhuma(cls):
        """Nenhum acesso a arquivos (padrao do uso embutido)."""
        return cls()

    def __repr__(self):
        return (
            f"Permissoes(ler={self.ler}, gravar={self.gravar}, "
            f"importar={self.importar}, raiz={self.raiz!r})"
        )


def _mensagem_os(erro):
    """Motivo curto de um OSError, sem o texto do sistema operacional."""
    if isinstance(erro, FileNotFoundError):
        return "arquivo nao encontrado"
    if isinstance(erro, IsADirectoryError):
        return "o caminho e uma pasta"
    if isinstance(erro, NotADirectoryError):
        return "parte do caminho nao e uma pasta"
    if isinstance(erro, PermissionError):
        return "o sistema operacional negou o acesso"
    return "falha do sistema operacional"


class Sistema:
    """Arquivos, argumentos e saida para um programa em execucao."""

    def __init__(self, permissoes=None, argumentos=None):
        self.permissoes = permissoes if permissoes is not None else Permissoes()
        if not isinstance(self.permissoes, Permissoes):
            raise TypeError("permissoes deve ser gurudev.Permissoes")
        self.argumentos = [str(a) for a in (argumentos or [])]

    # ------------------------------------------------------------ caminhos

    def resolver(self, caminho, operacao, permitido, dica):
        """Confere a permissao e a raiz; devolve o caminho a usar."""
        if not permitido:
            raise GuruDevError(
                f"{operacao}: acesso a arquivos nao permitido. "
                f"Quem executa o programa precisa conceder {dica}"
            )
        if not caminho:
            raise GuruDevError(f"{operacao}: o caminho nao pode ser vazio")
        if "\0" in caminho:
            raise GuruDevError(f"{operacao}: caminho invalido")
        raiz = self.permissoes.raiz
        if raiz is not None:
            real = os.path.realpath(caminho)
            try:
                dentro = os.path.commonpath([raiz, real]) == raiz
            except ValueError:  # unidades diferentes no Windows
                dentro = False
            if not dentro:
                raise GuruDevError(
                    f"{operacao}: '{caminho}' fica fora da pasta permitida"
                )
        return caminho

    def ler_texto(self, caminho, operacao):
        """Le um arquivo inteiro como texto UTF-8, sem traduzir quebras."""
        try:
            if os.path.getsize(caminho) > MAX_BYTES_LEITURA:
                raise GuruDevError(
                    f"{operacao}: '{caminho}' passa de {MAX_BYTES_LEITURA} bytes"
                )
            with open(caminho, "r", encoding="utf-8", newline="") as f:
                return f.read()
        except UnicodeDecodeError:
            raise GuruDevError(f"{operacao}: '{caminho}' nao esta em UTF-8") from None
        except OSError as e:
            raise GuruDevError(f"{operacao}: {_mensagem_os(e)}: '{caminho}'") from None

    def _escrever(self, caminho, texto, modo, operacao):
        caminho = self.resolver(
            caminho, operacao, self.permissoes.gravar, "permissao de gravacao"
        )
        try:
            dados = texto.encode("utf-8")
        except UnicodeEncodeError:
            raise GuruDevError(
                f"{operacao}: o texto tem caractere sem representacao em UTF-8"
            ) from None
        try:
            with open(caminho, modo) as f:
                f.write(dados)
        except OSError as e:
            raise GuruDevError(f"{operacao}: {_mensagem_os(e)}: '{caminho}'") from None
        return None

    # ------------------------------------------------------------ nativas

    def nativas(self):
        """Funcoes da linguagem ligadas a este sistema."""

        @_assinatura("ler_arquivo", "String")
        def ler_arquivo(caminho):
            """ler_arquivo(caminho) — conteudo do arquivo, em UTF-8."""
            caminho = self.resolver(
                caminho,
                "ler_arquivo()",
                self.permissoes.ler,
                "permissao de leitura",
            )
            return self.ler_texto(caminho, "ler_arquivo()")

        @_assinatura("escrever_arquivo", "String", "String")
        def escrever_arquivo(caminho, texto):
            """escrever_arquivo(caminho, texto) — cria ou substitui o arquivo."""
            return self._escrever(caminho, texto, "wb", "escrever_arquivo()")

        @_assinatura("anexar_arquivo", "String", "String")
        def anexar_arquivo(caminho, texto):
            """anexar_arquivo(caminho, texto) — escreve no fim do arquivo."""
            return self._escrever(caminho, texto, "ab", "anexar_arquivo()")

        @_assinatura("arquivo_existe", "String")
        def arquivo_existe(caminho):
            """arquivo_existe(caminho) — verdadeiro se for um arquivo."""
            caminho = self.resolver(
                caminho,
                "arquivo_existe()",
                self.permissoes.ler,
                "permissao de leitura",
            )
            return os.path.isfile(caminho)

        @_assinatura("args")
        def args():
            """args() — lista de textos passados ao programa."""
            return list(self.argumentos)

        @_assinatura("sair", "Int")
        def sair(codigo):
            """sair(codigo) — encerra o programa com o codigo de saida."""
            if not 0 <= codigo <= 255:
                raise GuruDevError("sair(): o codigo deve ficar entre 0 e 255")
            raise SaidaPrograma(codigo)

        return {
            "ler_arquivo": ler_arquivo,
            "escrever_arquivo": escrever_arquivo,
            "anexar_arquivo": anexar_arquivo,
            "arquivo_existe": arquivo_existe,
            "args": args,
            "sair": sair,
        }


# Nomes das funcoes de sistema, para ferramentas (documentacao, fuzz, GVM).
NOMES_SISTEMA = tuple(sorted(Sistema().nativas()))
