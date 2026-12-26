"""Testes unitarios da Etapa D — Carregador seguro de .gurub."""

from pathlib import Path
import re
import pytest

from gurudev.compilador import (
    calcular_sha256_corpo,
    compilar_codigo,
    serializar_gurub,
)
from gurudev.gvm import (
    GVM,
    ErroCarregamentoGurub,
    LimitesCarregador,
    carregar_gurub,
    carregar_gurub_bytes,
    carregar_gurub_texto,
)


def _reassinar_sha256(texto: str) -> str:
    """Recalcula o SHA-256 de um .gurub adulterado para testar validacoes internas.

    Isto demonstra na pratica por que SHA-256 detecta corrupcao mas nao falsificacao:
    quem altera o arquivo pode recalcular o hash; por isso todas as validacoes de
    cabecalho, limites, opcodes, operandos e saltos sao obrigatorias.
    """
    corpo, rodape = texto.split("[FOOTER]\n", 1)
    novo_hash = calcular_sha256_corpo(corpo)
    rodape_novo = re.sub(
        r"Checksum: SHA256-[0-9a-fA-F]{64}",
        f"Checksum: SHA256-{novo_hash}",
        rodape,
    )
    return corpo + "[FOOTER]\n" + rodape_novo


class TestCarregamentoValidoERoundTrip:
    def test_roundtrip_completo_disco_e_execucao(self, tmp_path: Path, capsys):
        codigo = """
[bloco]
  [sobrescrita]
    [nivel="ontologico"]
    [clave="espiritual"]
    [ont="relacao"]
    $$paradigma="funcional"$$
  [/sobrescrita]
  ¡codigo!
    funcao somar(Int a, Int b = 10) -> Int {
        return a + b;
    }
    Array xs = [1, 2, 3];
    Object o = {"texto": "ola\\nmundo", "f": somar};
    escrever(o.f(5), o.texto, xs.tamanho());
  !/codigo!
[/bloco]
"""
        mod_orig = compilar_codigo(codigo, fonte="demo.guru", autoria="Autor Teste")
        arq = tmp_path / "demo.gurub"
        arq.write_text(serializar_gurub(mod_orig), encoding="utf-8")

        mod_carregado = carregar_gurub(arq)
        assert mod_carregado.versao == "0.1.1"
        assert mod_carregado.autoria == "Autor Teste"
        assert mod_carregado.checksum == mod_orig.checksum
        assert len(mod_carregado.blocos) == len(mod_orig.blocos)
        assert mod_carregado.coordenadas == mod_orig.coordenadas

        res = GVM().executar(mod_carregado)
        assert res.codigo_saida == 0
        assert capsys.readouterr().out.strip() == "15 ola\nmundo 3"

    def test_sem_pickle_eval_exec_no_carregador_e_serializador(self):
        raiz = Path(__file__).resolve().parents[2]
        for rel in ("gurudev/gvm/carregador.py", "gurudev/compilador/gurub.py"):
            fonte = (raiz / rel).read_text(encoding="utf-8")
            # Remove docstrings/comentarios antes de procurar chamadas proibidas
            linhas_codigo = [
                ln for ln in fonte.splitlines() if not ln.lstrip().startswith("#")
            ]
            texto_cod = "\n".join(linhas_codigo)
            assert "import pickle" not in texto_cod
            assert "import marshal" not in texto_cod
            assert "eval(" not in texto_cod
            assert "exec(" not in texto_cod


class TestValidacaoIntegridadeECabecalho:
    def _base(self) -> str:
        return serializar_gurub(compilar_codigo("Int x = 1; se (x == 1) { x = 2; }"))

    def test_detecta_corrupcao_de_um_unico_byte(self):
        texto = self._base()
        corrompido = texto.replace("int 1", "int 9", 1)
        with pytest.raises(ErroCarregamentoGurub, match="SHA-256"):
            carregar_gurub_texto(corrompido)

    def test_recusa_signature_no_footer_e_footer_ausente(self):
        texto = self._base()
        com_sig = texto.replace("Authorship:", "Signature:")
        with pytest.raises(ErroCarregamentoGurub, match="Signature"):
            carregar_gurub_texto(com_sig)

        sem_footer = texto.split("[FOOTER]\n", 1)[0]
        with pytest.raises(ErroCarregamentoGurub, match=r"\[FOOTER\]"):
            carregar_gurub_texto(sem_footer)

    def test_recusa_cabecalho_versao_e_encoding_invalidos(self):
        base = self._base()

        assinatura_errada = _reassinar_sha256(
            base.replace("Signature: GURU", "Signature: EVIL", 1)
        )
        with pytest.raises(ErroCarregamentoGurub, match="assinatura"):
            carregar_gurub_texto(assinatura_errada)

        versao_errada = _reassinar_sha256(
            base.replace("Version: 0.1.1", "Version: 9.9.9", 1)
        )
        with pytest.raises(ErroCarregamentoGurub, match="versao"):
            carregar_gurub_texto(versao_errada)

        enc_errado = _reassinar_sha256(
            base.replace("Encoding: UTF-8", "Encoding: LATIN-1", 1)
        )
        with pytest.raises(ErroCarregamentoGurub, match="codificacao"):
            carregar_gurub_texto(enc_errado)

    def test_recusa_utf8_invalido_e_byte_nulo_e_arquivo_inexistente(self, tmp_path):
        with pytest.raises(ErroCarregamentoGurub, match="UTF-8"):
            carregar_gurub_bytes(b"\xff\xfe\xfd")
        with pytest.raises(ErroCarregamentoGurub, match="byte nulo"):
            carregar_gurub_bytes(b"[HEADER]\n\x00[FOOTER]\n")
        with pytest.raises(ErroCarregamentoGurub, match="nao foi possivel ler"):
            carregar_gurub(tmp_path / "nao_existe.gurub")


class TestValidacaoLimitesOpcodesOperandosESaltos:
    def _base(self) -> str:
        return serializar_gurub(
            compilar_codigo(
                "funcao f(Int a = 1) -> Int { return a + 1; }\n"
                "Int x = f();\n"
                "se (x > 0) { x = x + 1; }\n"
            )
        )

    def test_recusa_limites_excedidos(self):
        base = self._base()
        with pytest.raises(ErroCarregamentoGurub, match="limite"):
            carregar_gurub_bytes(
                base.encode("utf-8"), limites=LimitesCarregador(max_tamanho_bytes=32)
            )
        with pytest.raises(ErroCarregamentoGurub, match="constantes"):
            carregar_gurub_texto(base, limites=LimitesCarregador(max_constantes=0))
        with pytest.raises(ErroCarregamentoGurub, match="blocos"):
            carregar_gurub_texto(base, limites=LimitesCarregador(max_blocos=1))
        with pytest.raises(ErroCarregamentoGurub, match="instrucoes"):
            carregar_gurub_texto(
                base, limites=LimitesCarregador(max_instrucoes_bloco=1)
            )

    def test_recusa_opcode_desconhecido_mesmo_com_sha256_valido(self):
        adulterado = _reassinar_sha256(
            self._base().replace("HALT @L", "EXEC_SHELL @L", 1)
        )
        with pytest.raises(ErroCarregamentoGurub, match="opcode desconhecido"):
            carregar_gurub_texto(adulterado)

    def test_recusa_salto_fora_dos_limites_mesmo_com_sha256_valido(self):
        adulterado = _reassinar_sha256(
            re.sub(r"JUMP_IF_FALSE \d{4}", "JUMP_IF_FALSE 9999", self._base(), count=1)
        )
        with pytest.raises(ErroCarregamentoGurub, match="salto fora dos limites"):
            carregar_gurub_texto(adulterado)

    def test_recusa_constante_e_coordenada_e_bloco_fora_dos_limites(self):
        base = self._base()

        k_invalido = _reassinar_sha256(
            re.sub(r"LOAD K\d{4}", "LOAD K9999", base, count=1)
        )
        with pytest.raises(ErroCarregamentoGurub, match="constante K9999"):
            carregar_gurub_texto(k_invalido)

        c_invalido = _reassinar_sha256(base.replace("@C0000", "@C9999", 1))
        with pytest.raises(ErroCarregamentoGurub, match="coordenada @C9999"):
            carregar_gurub_texto(c_invalido)

        blk_invalido = _reassinar_sha256(
            re.sub(
                r'DECL_FUNC \{"bloco":\d+',
                'DECL_FUNC {"bloco":99',
                base,
                count=1,
            )
        )
        with pytest.raises(ErroCarregamentoGurub, match="bloco inexistente 99"):
            carregar_gurub_texto(blk_invalido)

    def test_recusa_operando_malformado_e_float_nan(self):
        base = self._base()

        op_ruim = _reassinar_sha256(base.replace('BINARY_OP "+"', 'BINARY_OP "**"', 1))
        with pytest.raises(ErroCarregamentoGurub, match="operador binario invalido"):
            carregar_gurub_texto(op_ruim)

        op_extra = _reassinar_sha256(base.replace("HALT @L", "HALT 123 @L", 1))
        with pytest.raises(ErroCarregamentoGurub, match="nao aceita operando"):
            carregar_gurub_texto(op_extra)

        nan_const = _reassinar_sha256(base.replace("int 1", "float NaN", 1))
        with pytest.raises(ErroCarregamentoGurub, match="nao finita"):
            carregar_gurub_texto(nan_const)

    def test_recusa_coordenada_fora_dos_eixos_no_context(self):
        base = self._base()
        coord_invalida = _reassinar_sha256(
            base.replace('"ontologia":null', '"ontologia":99', 1)
        )
        with pytest.raises(ErroCarregamentoGurub, match="coordenada invalida"):
            carregar_gurub_texto(coord_invalida)
