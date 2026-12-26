"""Testes unitarios da Etapa D — Comandos CLI em gurudev/comandos_gvm.py."""

import json
from pathlib import Path

from gurudev.comandos_gvm import cmd_compilar, cmd_executar, cmd_matriz
from gurudev.nativas import Builtins


class TestCmdMatriz:
    def test_tabela_json_e_filtros(self, tmp_path: Path, capsys):
        arq = tmp_path / "m.guru"
        arq.write_text(
            """
[bloco]
  [sobrescrita]
    [nivel="ontologico"]
    [clave="ciencia"]
    [ont="acao"]
  [/sobrescrita]
  ¡codigo!
    Int x = 1;
  !/codigo!
[/bloco]
""",
            encoding="utf-8",
        )

        assert cmd_matriz([str(arq)]) == 0
        out = capsys.readouterr().out
        assert "9:Ação" in out
        assert "2:Ciência" in out

        assert cmd_matriz([str(arq), "--json"]) == 0
        dados = json.loads(capsys.readouterr().out)
        assert dados["total_registros"] >= 2

        assert cmd_matriz([str(arq), "--campo", "ciencia", "--json"]) == 0
        filtrado = json.loads(capsys.readouterr().out)
        assert filtrado["modo_consulta"] == "plano"
        assert filtrado["total_encontrado"] >= 2

        assert (
            cmd_matriz(
                [
                    str(arq),
                    "--celula",
                    "--ontologia",
                    "acao",
                    "--campo",
                    "ciencia",
                    "--hermeneutica",
                    "ontologico",
                    "--json",
                ]
            )
            == 0
        )
        exato = json.loads(capsys.readouterr().out)
        assert exato["modo_consulta"] == "celula"
        assert exato["total_encontrado"] >= 2

    def test_erros_sem_excecao_crua(self, tmp_path: Path, capsys):
        assert cmd_matriz(["--help"]) == 0
        capsys.readouterr()

        assert cmd_matriz([]) == 1
        assert cmd_matriz([str(tmp_path / "nao_existe.guru")]) == 1
        assert cmd_matriz(["--invalida"]) == 1

        invalido = tmp_path / "ruim.guru"
        invalido.write_text(
            """
[bloco]
  [sobrescrita]
    [nivel="fora_dos_eixos"]
  [/sobrescrita]
  ¡codigo!
    Int x = 1;
  !/codigo!
[/bloco]
""",
            encoding="utf-8",
        )
        assert cmd_matriz([str(invalido)]) == 1
        err = capsys.readouterr().err
        assert "linha" in err


class TestCmdCompilarEExecutar:
    def test_compilar_ao_lado_do_fonte_e_executar(self, tmp_path: Path, capsys):
        fonte = tmp_path / "ola.guru"
        fonte.write_text('escrever("ola gvm", 2 + 3);\n', encoding="utf-8")

        assert cmd_compilar([str(fonte), "--autoria", "Guilherme"]) == 0
        out_comp = capsys.readouterr().out
        gurub = tmp_path / "ola.gurub"
        assert gurub.is_file()
        assert "SHA256-" in out_comp
        assert "Authorship: Guilherme" in gurub.read_text(encoding="utf-8")

        assert cmd_executar([str(gurub), "--rastro"]) == 0
        captured = capsys.readouterr()
        assert captured.out.strip() == "ola gvm 5"
        assert "[GVM]" in captured.err

    def test_compilar_rejeita_classe_e_erros(self, tmp_path: Path, capsys):
        assert cmd_compilar(["--help"]) == 0
        capsys.readouterr()
        assert cmd_compilar([]) == 1

        cls_arq = tmp_path / "c.guru"
        cls_arq.write_text("NOM classe A { Int x; }\n", encoding="utf-8")
        assert cmd_compilar([str(cls_arq)]) == 1
        err = capsys.readouterr().err
        assert "não suportado" in err
        assert "linha" in err

    def test_executar_propaga_sair_programa_e_argumentos_e_trata_corrupcao(
        self, tmp_path: Path, monkeypatch, capsys
    ):
        class SairPrograma(Exception):
            def __init__(self, codigo=0):
                super().__init__(str(codigo))
                self.codigo = codigo

        original = Builtins.registro

        def registro_custom(argumentos=None):
            t = original()
            t["argumentos"] = lambda: list(argumentos or [])

            def sair(c=0):
                raise SairPrograma(c)

            t["sair"] = sair
            return t

        monkeypatch.setattr(Builtins, "registro", staticmethod(registro_custom))

        fonte = tmp_path / "app.guru"
        fonte.write_text("escrever(argumentos()); sair(17);\n", encoding="utf-8")
        assert cmd_compilar([str(fonte)]) == 0
        capsys.readouterr()

        gurub = tmp_path / "app.gurub"
        codigo_saida = cmd_executar([str(gurub), "--", "alpha", "--flag"])
        assert codigo_saida == 17
        assert capsys.readouterr().out.strip() == "['alpha', '--flag']"

        # Arquivo corrompido devolve 1 sem traceback
        gurub.write_text(
            gurub.read_text(encoding="utf-8").replace("int 17", "int 99"),
            encoding="utf-8",
        )
        assert cmd_executar([str(gurub)]) == 1
        assert "SHA-256" in capsys.readouterr().err

        # Erros de argumentos
        assert cmd_executar(["--help"]) == 0
        assert cmd_executar([]) == 1
        assert cmd_executar([str(fonte)]) == 1
        assert cmd_executar([str(tmp_path / "faltando.gurub")]) == 1
