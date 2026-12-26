#!/usr/bin/env python3
"""
GuruDev REPL - Read-Eval-Print Loop
Prompt interativo para experimentar GuruDev.
"""

import re

from gurudev import __version__

# Texto entre aspas e comentarios nao contam na busca por blocos abertos.
_TEXTO_OU_COMENTARIO = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/', re.DOTALL)


class GuruDevRepl:
    """REPL interativo para GuruDev."""

    BANNER = [
        "",
        f"  GuruDev REPL v{__version__}",
        "  Hubstry-DeepTech",
        "",
        '  Digite codigo GuruDev. "sair" para encerrar.',
        "",
    ]

    def __init__(self, debug=False):
        self.debug = debug
        self.interp = None
        self._multiline_buffer = []
        self.codigo_saida = None  # preenchido quando o programa chama sair()

    def run(self):
        for line in self.BANNER:
            print(line)

        while True:
            prompt = "gurudev> " if not self._multiline_buffer else "...      "

            try:
                line = input(prompt)
            except (EOFError, KeyboardInterrupt):
                print()
                break

            # Comandos do REPL
            stripped = line.strip()
            if stripped == "sair" and not self._multiline_buffer:
                break
            if stripped == "limpar" and not self._multiline_buffer:
                self._init_interpreter()
                print("(interpreter reiniciado)")
                continue

            if not stripped:
                if self._multiline_buffer:
                    # Linha vazia finaliza o bloco
                    code = "\n".join(self._multiline_buffer)
                    self._multiline_buffer = []
                    self._exec(code)
                    if self.codigo_saida is not None:
                        break
                continue

            # Detectar se precisa de mais linhas, considerando o bloco inteiro
            if self._needs_more("\n".join(self._multiline_buffer + [stripped])):
                self._multiline_buffer.append(stripped)
                continue

            if self._multiline_buffer:
                self._multiline_buffer.append(stripped)
                code = "\n".join(self._multiline_buffer)
                self._multiline_buffer = []
            else:
                code = stripped

            self._exec(code)
            if self.codigo_saida is not None:
                break

    def _init_interpreter(self):
        from gurudev.interpreter import Interpreter
        from gurudev.sistema import Permissoes

        # No modo interativo quem digita e o proprio usuario: arquivos liberados.
        self.interp = Interpreter(permissoes=Permissoes.todas())

    def _exec(self, code):
        from gurudev.parser import parse

        # Injetar ; automaticamente se nao termina com ; ou }
        s = code.rstrip()
        if (
            not s.endswith(";")
            and not s.endswith("}")
            and not s.endswith("!/codigo!")
            and not s.endswith("?/python?")
        ):
            code = s + ";"

        try:
            ast = parse(code, debug=self.debug)
            if ast is None:
                print("  Erro: parsing falhou.")
                return

            if self.interp is None:
                self._init_interpreter()

            self.interp.interpretar(ast)
            self.codigo_saida = self.interp.codigo_saida

        except Exception as e:
            print(f"  {type(e).__name__}: {e}")

    def _needs_more(self, codigo):
        """Verifica se o codigo digitado abriu algo que precisa ser fechado."""
        line = _TEXTO_OU_COMENTARIO.sub(
            lambda m: '""' if m.group().startswith('"') else " ", codigo
        ).rstrip()
        # Contar delimitadores abertos
        opens = line.count("{") + line.count("(") + line.count("[")
        closes = line.count("}") + line.count(")") + line.count("]")
        if opens > closes:
            return True
        # Linha termina com operador (continuacao)
        if line.endswith(("->", "+", "-", "*", ",")):
            return True
        return False
