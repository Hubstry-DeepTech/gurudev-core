"""Teste diferencial: o interpretador e o gabarito; a GVM tem de concordar.

Roda os exemplos, os programas de uso geral, o corpus de tests/fuzz_regressoes
e os textos de programa escritos nos arquivos de teste, nos dois, e compara
saida, saida de erro, mensagem de erro, linha do erro e codigo de saida.
"""

import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "diferencial"))

import comparar  # noqa: E402

MOTIVOS_CONHECIDOS = {
    "classe",
    "importar",
    "super",
    "tentar/capturar",
    "compensacao (COMPENSATE reservado)",
    "paralelo (PARALLELIZE reservado)",
    "subescrita em outra linguagem",
    "coordenada fora dos eixos da GuruMatrix",
}


@pytest.fixture(scope="module")
def rodada():
    return comparar.rodar()


def test_nenhuma_divergencia(rodada):
    resultados, resumo = rodada
    divergentes = [
        (r["origem"], r["interpretador"], r["gvm"])
        for r in resultados
        if r["veredito"] == "divergente"
    ]
    assert divergentes == []
    assert resumo["divergente"] == 0


def test_o_corpus_e_grande_e_todos_os_grupos_foram_comparados(rodada):
    _, resumo = rodada
    assert set(resumo["por_grupo"]) == {
        "exemplos",
        "uso_geral",
        "tests_regressao",
        "tests_conf",
        "tests_textos",
    }
    assert resumo["igual"] >= 550
    assert resumo["iguais_com_sucesso"] >= 250
    assert resumo["iguais_com_erro"] >= 250
    assert resumo["total"] == (
        resumo["igual"] + resumo["nao_suportado"] + resumo["sem_veredito"]
    )
    # laco sem fim no corpus deixaria o caso sem veredito
    assert resumo["sem_veredito"] == 0


def test_todo_programa_recusado_tem_motivo_conhecido(rodada):
    resultados, resumo = rodada
    assert set(resumo["motivos"]) <= MOTIVOS_CONHECIDOS, resumo["motivos"]
    assert sum(resumo["motivos"].values()) == resumo["nao_suportado"]


def test_programas_de_uso_geral_sem_classes_rodam_iguais_na_gvm(rodada):
    resultados, _ = rodada
    uso = [r for r in resultados if r["grupo"] == "uso_geral"]
    por_programa = {}
    for r in uso:
        nome = r["origem"].split(" ")[0].rsplit("/", 1)[1]
        por_programa.setdefault(nome, set()).add(r["veredito"])
    for nome in ("contar.guru", "csv_vendas.guru", "json_pedidos.guru"):
        assert por_programa[nome] == {"igual"}, nome
    assert por_programa["algoritmos.guru"] == {"igual"}
    # o projeto em varios arquivos usa importar e classes: fica fora da GVM v0.1
    assert por_programa["principal.guru"] == {"nao_suportado"}


def test_limite_de_tempo_interrompe_os_dois_lados():
    # montado aqui para nao entrar, ele mesmo, no corpus de textos dos testes
    laco = "enquanto (verdadeiro)" + " { }"
    caso = comparar.Caso("laco", "avulso", laco)
    antes = comparar.TEMPO_LIMITE
    comparar.TEMPO_LIMITE = 0.3
    try:
        assert comparar.comparar(caso)["veredito"] == "sem_veredito"
    finally:
        comparar.TEMPO_LIMITE = antes


def test_divergencia_seria_detectada(monkeypatch):
    """Contraprova: se a GVM errasse a conta, o comparador acusaria."""
    from gurudev import operadores

    original = operadores.binario
    chamadas = {"n": 0}

    def trocado(op, a, b, linha=0):
        chamadas["n"] += 1
        # so a segunda execucao (a da GVM) recebe o resultado errado
        if op == "+" and chamadas["n"] > 1:
            return original("-", a, b, linha)
        return original(op, a, b, linha)

    monkeypatch.setattr(operadores, "binario", trocado)
    caso = comparar.Caso("soma", "avulso", "escrever(5 + 3);")
    r = comparar.comparar(caso)
    assert r["veredito"] == "divergente"
    assert r["interpretador"][1] == "8\n" and r["gvm"][1] == "2\n"


def test_saida_de_erro_e_entrada_padrao_entram_na_comparacao():
    # montado aqui para nao entrar, ele mesmo, no corpus de textos dos testes
    programa = "\n".join(
        [
            "String texto = ler_entrada_toda();",
            'escrever_erro("lido:", tamanho(texto));',
            "escrever(div_inteira(-7, 3), formatar_numero(2.675, 2));",
            'escrever(eh_numero(texto.trim()), eh_numero("1,5"));',
            "sair(4);",
        ]
    )
    caso = comparar.Caso("biblioteca", "avulso", programa, entrada="12.5\n")
    r = comparar.comparar(caso)
    assert r["veredito"] == "igual", r
    estado, saida, codigo, mensagem, linha, erros = comparar._executar(
        lambda permissoes: comparar.Interpreter(permissoes=permissoes).interpretar(
            comparar.parse_com_erros(programa)[0]
        ),
        caso,
    )
    assert (estado, codigo, mensagem, linha) == ("ok", 4, None, None)
    assert saida == "-3 2.67\nverdadeiro falso\n"
    assert erros == "lido: 5\n"


def test_divergencia_so_na_saida_de_erro_seria_detectada(monkeypatch):
    """Contraprova: texto a mais na saida de erro da GVM e divergencia."""

    class GVMComRuido(comparar.GVM):
        def executar(self, programa):
            print("ruido", file=sys.stderr)
            return super().executar(programa)

    monkeypatch.setattr(comparar, "GVM", GVMComRuido)
    caso = comparar.Caso("eco", "avulso", "escrever(5 + 3);")
    r = comparar.comparar(caso)
    assert r["veredito"] == "divergente"
    assert r["interpretador"][1] == r["gvm"][1] == "8\n"
    assert r["interpretador"][5] == "" and r["gvm"][5] == "ruido\n"


def test_saida_de_erro_sem_fim_tambem_e_interrompida():
    laco = "enquanto (verdadeiro)" + ' { escrever_erro("aaaaaaaaaaaaaaaaaaaa"); }'
    caso = comparar.Caso("laco", "avulso", laco)
    assert comparar.comparar(caso)["veredito"] == "sem_veredito"


def test_tabela_traz_os_numeros(rodada):
    _, resumo = rodada
    texto = comparar.tabela(resumo)
    assert f"Programas comparados: {resumo['total']}" in texto
    assert "TOTAL" in texto and "Nao suportados, por motivo:" in texto
