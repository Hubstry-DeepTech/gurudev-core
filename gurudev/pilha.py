"""
GuruDev — pilha propria para recursao profunda.

O interpretador percorre a arvore do programa com chamadas Python: cada
chamada de funcao GuruDev ocupa alguns quadros da pilha do Python. Com o
limite padrao do Python (1000 quadros), a recursao parava perto de 98 niveis.

`executar_com_pilha` roda uma funcao numa thread com pilha de tamanho
conhecido e, so durante essa execucao, eleva o limite de recursao do Python
na mesma proporcao. O tamanho da pilha e fixado por este modulo, e nao pelo
sistema operacional, de modo que a conta vale em Linux, macOS e Windows.
Se o programa ainda assim passar do limite, o Python levanta RecursionError,
que o interpretador converte em erro da linguagem.

O limite de recursao do Python vale para o processo inteiro. Por isso este
modulo e usado pela linha de comando, que e dona do processo; o uso embutido
(`Interpreter()` direto) nao mexe em nada disso, a menos que o hospedeiro
chame `executar_com_pilha` por conta propria.
"""

import sys
import threading

# Quadros Python reservados para cada nivel de chamada GuruDev. Medido: 7 por
# nivel numa funcao recursiva simples; o restante cobre expressoes e blocos
# aninhados entre uma chamada e outra.
QUADROS_POR_NIVEL = 40
# Quadros para o hospedeiro (CLI, pytest) e para a biblioteca padrao.
QUADROS_BASE = 1000
# Pilha nativa reservada por quadro Python. Medido em Linux x86-64: cerca de
# 1,1 KB por quadro no CPython 3.10 (o que mais consome) e menos de 0,2 KB do
# 3.11 em diante. O valor abaixo deixa folga de mais de tres vezes.
BYTES_POR_QUADRO = 4096
PILHA_MINIMA = 16 * 1024 * 1024
PILHA_MAXIMA = 1024 * 1024 * 1024
NO_WINDOWS = sys.platform == "win32"
if NO_WINDOWS:
    # O Python no Windows recusa pilha de 256 MiB ou mais. Do 3.11 em diante,
    # 1 KB por quadro ainda deixa folga de cinco vezes sobre o medido acima.
    PILHA_MAXIMA = 255 * 1024 * 1024
    if sys.version_info >= (3, 11):
        BYTES_POR_QUADRO = 1024
PAGINA = 4096

_trava = threading.Lock()


def limite_de_quadros(niveis):
    """Limite de recursao do Python para `niveis` chamadas GuruDev."""
    return QUADROS_BASE + max(int(niveis), 0) * QUADROS_POR_NIVEL


def tamanho_da_pilha(niveis):
    """Bytes de pilha para `niveis` chamadas GuruDev, em paginas inteiras."""
    bytes_ = limite_de_quadros(niveis) * BYTES_POR_QUADRO
    bytes_ = min(max(bytes_, PILHA_MINIMA), PILHA_MAXIMA)
    return (bytes_ // PAGINA) * PAGINA


def niveis_garantidos(pilha):
    """Quantos niveis GuruDev cabem numa pilha de `pilha` bytes."""
    return max((pilha // BYTES_POR_QUADRO - QUADROS_BASE) // QUADROS_POR_NIVEL, 0)


def cabe_na_pilha(niveis):
    """Falso quando o sistema nao aceita pilha para `niveis` chamadas."""
    return (
        not NO_WINDOWS or limite_de_quadros(niveis) * BYTES_POR_QUADRO <= PILHA_MAXIMA
    )


def executar_com_pilha(funcao, niveis):
    """Executa `funcao()` com pilha para `niveis` chamadas GuruDev aninhadas.

    Devolve o que a funcao devolver e repassa a excecao que ela levantar
    (inclusive SystemExit e KeyboardInterrupt). Se a thread nao puder ser
    criada com a pilha pedida, levanta RuntimeError: quem chama decide se
    roda com menos niveis.
    """
    resultado = {}

    def alvo():
        try:
            resultado["valor"] = funcao()
        except BaseException as erro:  # repassado a quem chamou
            resultado["erro"] = erro

    pilha = tamanho_da_pilha(niveis)
    if not cabe_na_pilha(niveis):
        # Sem isso, o processo poderia cair em vez de acusar erro da linguagem.
        raise RuntimeError(f"a pilha do Windows nao comporta {niveis} niveis")
    with _trava:
        limite_anterior = sys.getrecursionlimit()
        try:
            pilha_anterior = threading.stack_size(pilha)
        except (ValueError, RuntimeError) as erro:
            raise RuntimeError(
                f"nao foi possivel reservar pilha de {pilha} bytes"
            ) from erro
        # O limite sobe antes de a thread nascer: assim ela ja comeca com ele.
        sys.setrecursionlimit(max(limite_anterior, limite_de_quadros(niveis)))
        try:
            thread = threading.Thread(target=alvo, name="gurudev", daemon=True)
            try:
                thread.start()
            except (RuntimeError, MemoryError) as erro:
                raise RuntimeError(
                    f"nao foi possivel criar a thread com pilha de {pilha} bytes"
                ) from erro
            finally:
                threading.stack_size(pilha_anterior)
            while thread.is_alive():
                # join com prazo: Ctrl+C chega a thread principal entre esperas
                thread.join(0.1)
        finally:
            sys.setrecursionlimit(limite_anterior)
    if "erro" in resultado:
        raise resultado["erro"]
    return resultado.get("valor")
