"""
fuzz/executor_portatil.py — Executor sem fork, para qualquer plataforma.

Cada programa roda num processo Python novo, iniciado com `subprocess`. É mais
lento que `fuzz/executor.py` (paga a importação a cada programa), mas não
depende de fork nem de sinais, e por isso funciona no Windows. Tem o mesmo
`rodar(codigo)`, com os mesmos valores de "status", "exc", "msg" e "saida".

Só tem limite de tempo: serve para programas conhecidos (as regressões de
tests/fuzz_regressoes), não para fuzzing em massa.
"""

import json
import os
import subprocess
import sys
import tempfile

import executor as com_fork

PILHA = 64 * 1024 * 1024  # a thread principal do Windows só tem 1 MiB


class ExecutorPortatil:
    def __init__(self, repo, timeout=com_fork.PADRAO_TIMEOUT):
        self.repo = os.path.abspath(repo)
        self.timeout = timeout

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def rodar(self, codigo):
        with tempfile.TemporaryDirectory(
            prefix="guru-fuzz-", ignore_cleanup_errors=True
        ) as pasta:
            try:
                p = subprocess.run(
                    [
                        sys.executable,
                        "-X",
                        "utf8",
                        os.path.abspath(__file__),
                        self.repo,
                    ],
                    input=json.dumps(codigo).encode("ascii"),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    cwd=pasta,
                    # folga para iniciar o Python em máquina lenta
                    timeout=self.timeout + 25,
                )
            except subprocess.TimeoutExpired:
                return {"status": "TIMEOUT", "local": "?"}
        try:
            return json.loads(p.stdout)
        except ValueError:
            return {"status": "MORTO", "msg": f"exit {p.returncode}"}


def _avaliar(codigo, repo):
    import io
    import random

    from gurudev import interpreter as mod_interp
    from gurudev import lexer as mod_lexer
    from gurudev import parser as mod_parser

    sys.stdin = io.StringIO("entrada\n" * 64)
    saida = com_fork._SaidaLimitada()
    sys.stdout = sys.stderr = io.StringIO()
    parser = mod_parser.build_parser(debug=False)
    sys.stdout = sys.stderr = saida
    random.seed(0)
    sys.setrecursionlimit(3000)
    mod_interp.builtins = com_fork._builtins_restritos()

    r, fase = {}, "PARSER"
    try:
        ast = parser.parse(codigo, lexer=mod_lexer.build_lexer())
        if ast is None:
            r["status"] = "SINTAXE"
        else:
            fase = "INTERP"
            mod_interp.Interpreter().interpretar(ast)
            r["status"] = "OK"
    except mod_interp.GuruDevError as e:
        r.update(status="ERRO_GURU", exc="GuruDevError", msg=str(e)[:300])
    except BaseException as e:  # noqa: BLE001 — queremos tudo
        especiais = {RecursionError: "RECURSAO", MemoryError: "MEMORIA"}
        local, _ = com_fork._local_no_repo(
            e.__traceback__, os.path.join(repo, "gurudev")
        )
        if fase == "PARSER" and "gurudev_lexer" in local:
            fase = "LEXER"
        r.update(
            status=especiais.get(type(e), f"CRASH_{fase}"),
            exc=type(e).__name__,
            msg=str(e)[:300],
            local=local,
        )
    r["saida"] = saida.texto()[:500]
    return r


def _principal(repo):
    import threading

    sys.path.insert(0, repo)
    codigo = json.loads(sys.stdin.buffer.read())
    canal = sys.stdout.buffer
    resultado = {}
    threading.stack_size(PILHA)
    t = threading.Thread(target=lambda: resultado.update(_avaliar(codigo, repo)))
    t.start()
    t.join()
    canal.write(json.dumps(resultado, default=str).encode("ascii"))
    canal.flush()


if __name__ == "__main__":
    _principal(sys.argv[1])
