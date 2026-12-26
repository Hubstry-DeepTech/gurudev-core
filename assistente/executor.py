"""Execucao isolada de codigo GuruDev ja aprovado pela politica.

O codigo roda em processo separado, em diretorio temporario, sem entrada
padrao, com ambiente minimo e sem acesso a arquivos. Tempo e saida sao
limitados enquanto o programa roda. Memoria e CPU sao limitadas pelo processo
auxiliar (`assistente.processo_isolado`), que recusa a execucao quando nao
consegue aplicar uma protecao obrigatoria.

Isto nao substitui um sandbox de sistema operacional. Por isso o servidor do
Assistente nao executa codigo por padrao (POL-04).
"""

import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from assistente import politica
from assistente.processo_isolado import CODIGO_RECUSA, MARCA

RAIZ = Path(__file__).resolve().parent.parent
_BLOCO = 8192


class _Coletor:
    """Le um cano ate o orcamento; o excedente e descartado, nunca guardado."""

    def __init__(self, cano, orcamento, ao_exceder):
        self.cano = cano
        self.orcamento = orcamento
        self.ao_exceder = ao_exceder
        self.dados = bytearray()
        self.excedeu = False
        self.thread = threading.Thread(target=self._ler, daemon=True)
        self.thread.start()

    def _ler(self):
        try:
            while True:
                bloco = self.cano.read1(_BLOCO)
                if not bloco:
                    return
                livre = self.orcamento - len(self.dados)
                self.dados += bloco[:livre]
                if len(bloco) > livre and not self.excedeu:
                    self.excedeu = True
                    self.ao_exceder()
        except (OSError, ValueError):  # cano fechado
            return

    def texto(self):
        texto = bytes(self.dados).decode("utf-8", errors="replace")
        texto = texto.replace("\r\n", "\n")
        if self.excedeu or len(texto) > politica.MAX_SAIDA:
            return texto[: politica.MAX_SAIDA] + "\n[saida truncada]"
        return texto


def _encerrar(processo):
    """Encerra o processo e, em POSIX, os filhos que ele tenha criado."""
    if processo.poll() is not None:  # ja terminou: o numero pode ser de outro
        return
    try:
        if os.name == "posix":
            os.killpg(processo.pid, signal.SIGKILL)
        else:
            processo.kill()
    except (OSError, ProcessLookupError):
        pass


def _rodar(comando, ambiente, limite):
    """(codigo de saida, saida, erros, motivo da interrupcao ou None)."""
    processo = subprocess.Popen(
        comando,
        cwd=RAIZ,
        env=ambiente,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=os.name == "posix",
    )
    parar = lambda: _encerrar(processo)  # noqa: E731
    saida = _Coletor(processo.stdout, politica.MAX_BYTES_SAIDA, parar)
    erros = _Coletor(processo.stderr, politica.MAX_BYTES_SAIDA, parar)
    motivo = None
    try:
        processo.wait(timeout=limite)
    except subprocess.TimeoutExpired:
        motivo = f"POL-03: tempo limite de {limite} s excedido"
    finally:
        _encerrar(processo)
        processo.wait()
        for coletor in (saida, erros):
            coletor.thread.join(timeout=5)
            if not coletor.thread.is_alive():
                coletor.cano.close()
    if saida.excedeu or erros.excedeu:
        motivo = f"POL-03: limite de saida de {politica.MAX_BYTES_SAIDA} bytes excedido"
    return processo.returncode, saida.texto(), erros.texto().strip(), motivo


def _comando(pasta, arquivo):
    comando = [
        sys.executable,
        "-E",
        "-s",
        "-X",
        "utf8",
        "-m",
        "assistente.processo_isolado",
        str(politica.TEMPO_LIMITE + 1),
    ]
    if os.environ.get("GURU_SEM_LIMITE_DE_MEMORIA") == "1":  # so vale no macOS
        comando.append("--sem-limite-de-memoria")
    # Codigo gerado por IA nao le, nao grava e nao importa nada fora da
    # pasta temporaria.
    comando += ["run", "--sem-arquivos", f"--raiz-arquivos={pasta}", str(arquivo)]
    return comando


def executar(codigo, tempo_limite=None):
    """Executa codigo GuruDev. Retorna dict com ok, saida, erro e tempo.

    Recusa (sem executar) o que a politica nao permitir e o que nao puder
    rodar com as protecoes obrigatorias.
    """
    decisao = politica.avaliar_codigo(codigo)
    if not decisao.permitido:
        return {
            "ok": False,
            "executado": False,
            "saida": "",
            "erro": f"{decisao.regra}: {decisao.motivo}",
            "tempo": 0.0,
        }
    limite = tempo_limite or politica.TEMPO_LIMITE
    ambiente = {
        "PATH": os.environ.get("PATH", ""),
        "LANG": "C.UTF-8",
        "PYTHONIOENCODING": "utf-8",
    }
    if os.name == "nt":  # Windows precisa destas para iniciar processos
        for nome in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP"):
            if nome in os.environ:
                ambiente[nome] = os.environ[nome]
    with tempfile.TemporaryDirectory(
        prefix="guru_", ignore_cleanup_errors=True
    ) as pasta:
        arquivo = Path(pasta) / "programa.guru"
        arquivo.write_text(codigo + "\n", "utf-8")
        inicio = time.monotonic()
        retorno, saida, erros, motivo = _rodar(
            _comando(pasta, arquivo), ambiente, limite
        )
        tempo = round(time.monotonic() - inicio, 3)
    if retorno == CODIGO_RECUSA and erros.startswith(MARCA):
        faltam = erros[len(MARCA) :].strip()
        return {
            "ok": False,
            "executado": False,
            "saida": "",
            "erro": f"POL-04: protecao obrigatoria indisponivel: {faltam}",
            "tempo": tempo,
        }
    return {
        "ok": retorno == 0 and motivo is None,
        "executado": True,
        "saida": saida,
        "erro": motivo or erros,
        "tempo": tempo,
    }
