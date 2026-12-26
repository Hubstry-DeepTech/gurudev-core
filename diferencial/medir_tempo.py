#!/usr/bin/env python3
"""
Mede o tempo do interpretador e da GVM nos mesmos programas.

Para cada programa, mede so a execucao: no interpretador, a AST ja analisada;
na GVM, o programa ja compilado. O tempo de analisar, compilar e carregar o
.gurub aparece em colunas separadas. Cada medida e a mediana de N rodadas, com
a saida do programa descartada.

Uso: python diferencial/medir_tempo.py [rodadas]
"""

import contextlib
import io
import os
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from gurudev.compilador import compilar  # noqa: E402
from gurudev.gurub import desserializar, serializar  # noqa: E402
from gurudev.gvm import GVM  # noqa: E402
from gurudev.interpreter import Interpreter  # noqa: E402
from gurudev.parser import parse_com_erros  # noqa: E402

PROGRAMAS = {
    "recursao (fib 21)": """
funcao fib(Int n) -> Int { se (n < 2) { retorna n; } retorna fib(n - 1) + fib(n - 2); }
escrever(fib(21));
""",
    "laco (soma ate 200 mil)": """
Int soma = 0;
para (Int i = 0; i < 200000; i = i + 1) { soma = soma + i % 7; }
escrever(soma);
""",
    "listas (30 mil itens)": """
funcao dobro(Int x) { retorna x * 2; }
funcao par(Int x) { retorna x % 4 == 0; }
Array a = [];
para (Int i = 0; i < 30000; i = i + 1) { a.adicionar(i); }
Array b = a.mapear(dobro).filtrar(par);
Int total = 0;
para (Int v : b) { total = total + v; }
escrever(total);
""",
    "texto e objetos (20 mil)": """
Object contagem = {};
String letras = "abcdefghij";
para (Int i = 0; i < 20000; i = i + 1) {
    String chave = letras[i % 10] + letras[(i * 7) % 10];
    se (contagem.tem_chave(chave)) { contagem[chave] = contagem[chave] + 1; }
    senao { contagem[chave] = 1; }
}
escrever(contagem.tamanho());
""",
    "crivo (primos ate 30 mil)": """
Array primo = [];
para (Int i = 0; i <= 30000; i = i + 1) { primo.adicionar(verdadeiro); }
Int quantos = 0;
para (Int n = 2; n <= 30000; n = n + 1) {
    se (primo[n]) {
        quantos = quantos + 1;
        Int m = n * n;
        enquanto (m <= 30000) { primo[m] = falso; m = m + n; }
    }
}
escrever(quantos);
""",
}


def _mediana(funcao, rodadas):
    tempos, saida = [], None
    for _ in range(rodadas):
        texto = io.StringIO()
        inicio = time.perf_counter()
        with contextlib.redirect_stdout(texto):
            funcao()
        tempos.append(time.perf_counter() - inicio)
        saida = texto.getvalue()
    return statistics.median(tempos), saida


def medir(rodadas=5):
    linhas = []
    for nome, fonte in PROGRAMAS.items():
        inicio = time.perf_counter()
        arvore, erros = parse_com_erros(fonte)
        t_analise = time.perf_counter() - inicio
        assert arvore is not None and not erros, nome
        inicio = time.perf_counter()
        dados = serializar(compilar(arvore, "medida.guru"))
        t_compilar = time.perf_counter() - inicio
        inicio = time.perf_counter()
        programa = desserializar(dados)
        t_carregar = time.perf_counter() - inicio
        t_interp, saida_i = _mediana(
            lambda: Interpreter(max_recursao=100).interpretar(arvore), rodadas
        )
        t_gvm, saida_g = _mediana(
            lambda: GVM(max_recursao=100).executar(programa), rodadas
        )
        assert saida_i == saida_g, nome
        linhas.append((nome, t_interp, t_gvm, t_analise, t_compilar, t_carregar))
    return linhas


def tabela(linhas):
    saida = [
        f"Python {sys.version.split()[0]} em {sys.platform}; tempos em milissegundos",
        "",
        f"{'programa':<28}{'interp.':>9}{'GVM':>9}{'GVM/int.':>10}"
        f"{'analisar':>10}{'compilar':>10}{'carregar':>10}",
    ]
    for nome, ti, tg, ta, tc, tl in linhas:
        saida.append(
            f"{nome:<28}{ti * 1000:>9.1f}{tg * 1000:>9.1f}{tg / ti:>10.2f}"
            f"{ta * 1000:>10.1f}{tc * 1000:>10.1f}{tl * 1000:>10.1f}"
        )
    return "\n".join(saida)


if __name__ == "__main__":
    print(tabela(medir(int(sys.argv[1]) if len(sys.argv) > 1 else 5)))
