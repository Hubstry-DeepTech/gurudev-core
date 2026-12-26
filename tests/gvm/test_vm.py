"""Testes unitarios da Etapa C — Maquina Virtual de Pilha (GVM)."""

import sys
import pytest

from gurudev.compilador import compilar_codigo
from gurudev.erros import GuruDevError
from gurudev.gvm import GVM
from gurudev.nativas import Builtins


def _executar(codigo, capsys=None, **kwargs):
    mod = compilar_codigo(codigo)
    vm = GVM(**kwargs)
    res = vm.executar(mod)
    saida = capsys.readouterr().out.strip() if capsys is not None else ""
    return res, saida


class TestExecucaoBasicaEControle:
    def test_variaveis_operadores_e_curto_circuito(self, capsys):
        codigo = """
        Int chamadas = 0;
        funcao efeito(Bool v) -> Bool {
            chamadas = chamadas + 1;
            return v;
        }
        Bool a = falso && efeito(verdadeiro);
        Bool b = verdadeiro || efeito(falso);
        Bool c = verdadeiro && efeito(verdadeiro);
        Bool d = falso || efeito(falso);
        escrever(a, b, c, d, chamadas);
        escrever(1 == verdadeiro, 0 == falso, 1 == 1.0);
        escrever([1, 2] + [3], "x=" + 10);
        """
        res, saida = _executar(codigo, capsys)
        assert res.codigo_saida == 0
        linhas = saida.splitlines()
        assert linhas[0] == "falso verdadeiro verdadeiro falso 2"
        assert linhas[1] == "falso falso verdadeiro"
        assert linhas[2] == "[1, 2, 3] x=10"

    def test_lacos_escopo_break_continue_e_para_cada(self, capsys):
        codigo = """
        Int soma = 0;
        para (Int i = 0; i < 6; i = i + 1) {
            constante Int dobro = i * 2;
            se (i == 2) { continua; }
            se (i == 5) { quebra; }
            soma = soma + dobro;
        }
        Array xs = [10, 20, 30, 40];
        Int soma2 = 0;
        para (Int x : xs) {
            se (x == 20) { continua; }
            se (x == 40) { quebra; }
            soma2 = soma2 + x;
        }
        Int k = 0;
        enquanto (k < 10) {
            k = k + 1;
            se (k == 4) { quebra; }
        }
        escrever(soma, soma2, k);
        """
        _, saida = _executar(codigo, capsys)
        # i = 0,1,3,4 -> dobro = 0+2+6+8 = 16; xs = 10+30 = 40; k = 4
        assert saida == "16 40 4"

    def test_constante_e_casos_gramaticais(self, capsys):
        codigo = """
        constante Array c = [1, 2];
        Array copia = c.copiar();
        copia.adicionar(3);
        Array orig = [10, 20];
        ABL.Array clone = orig;
        clone.adicionar(30);
        DAT.Int destino = 99;
        escrever(c.tamanho(), orig.tamanho(), clone.tamanho(), destino);
        """
        res, saida = _executar(codigo, capsys)
        assert saida == "2 2 3 99"
        assert res.recipients["destino"] == 99

        with pytest.raises(GuruDevError, match="'k' e constante"):
            _executar('constante Object k = {"xs": [1]}; k["xs"].adicionar(2);')

        with pytest.raises(GuruDevError, match="'k' e constante"):
            _executar("constante Array k = [1, 2]; k[0] = 9;")


class TestFuncoesEscopoERecursaoSemPilhaPython:
    def test_closures_funcoes_como_valor_e_mapear_filtrar(self, capsys):
        codigo = """
        funcao contador() {
            Int c = 0;
            funcao mais() -> Int {
                c = c + 1;
                return c;
            }
            return mais;
        }
        funcao par(Int n) -> Bool { return n % 2 == 0; }
        funcao dobro(Int n) -> Int { return n * 2; }
        Funcao a = contador();
        Funcao b = contador();
        a(); a();
        escrever(a(), b());
        escrever([1, 2, 3, 4].filtrar(par).mapear(dobro));
        Object o = {"f": dobro};
        escrever(o.f(7), tipo_de(dobro), dobro == dobro, a == b);
        """
        _, saida = _executar(codigo, capsys)
        assert saida.splitlines() == [
            "3 1",
            "[4, 8]",
            "14 Funcao verdadeiro falso",
        ]

    def test_valores_padrao_avaliados_no_ambiente_de_definicao_e_ins(self, capsys):
        codigo = """
        Int q = 5;
        funcao f(Int a = q, Int b = q + 1) -> Int {
            return a + b;
        }
        funcao h() {
            Int q = 100;
            escrever(f(), f(2), INS.f());
        }
        h();
        """
        _, saida = _executar(codigo, capsys)
        assert saida == "11 8 11"

    def test_recursao_profunda_sem_recursao_do_python(self, capsys):
        limite_py = sys.getrecursionlimit()
        profundidade = limite_py + 300
        codigo = f"""
        funcao descer(Int n) -> Int {{
            se (n <= 0) {{ return 0; }}
            return 1 + descer(n - 1);
        }}
        escrever(descer({profundidade}));
        """
        res, saida = _executar(codigo, capsys, max_recursao=profundidade + 50)
        assert res.codigo_saida == 0
        assert saida == str(profundidade)

    def test_estouro_de_recursao_na_gvm_e_via_mapear(self):
        with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
            _executar("funcao f(Int n) { return f(n + 1); } f(0);", max_recursao=20)
        with pytest.raises(GuruDevError, match="profundidade maxima de recursao"):
            _executar(
                "funcao r(Int x) { return [x].mapear(r); } r(1);", max_recursao=20
            )


class TestExtensibilidadeNativasSairProgramaEArgumentos:
    def test_nativa_nova_funciona_sem_mudar_gvm(self, monkeypatch, capsys):
        original = Builtins.registro

        def registro_estendido():
            tabela = original()
            tabela["triplo_novo"] = lambda x: x * 3
            tabela["CONSTANTE_NOVA"] = 77
            return tabela

        monkeypatch.setattr(Builtins, "registro", staticmethod(registro_estendido))

        codigo = """
        escrever(triplo_novo(4), CONSTANTE_NOVA);
        escrever([1, 2, 3].mapear(triplo_novo));
        """
        _, saida = _executar(codigo, capsys)
        assert saida.splitlines() == ["12 77", "[3, 6, 9]"]

    def test_excecao_sair_programa_encerra_com_codigo(self, monkeypatch, capsys):
        class SairPrograma(Exception):
            def __init__(self, codigo=0):
                super().__init__(f"saida {codigo}")
                self.codigo = codigo

        original = Builtins.registro

        def registro_com_sair():
            tabela = original()

            def sair(cod=0):
                raise SairPrograma(cod)

            tabela["sair"] = sair
            return tabela

        monkeypatch.setattr(Builtins, "registro", staticmethod(registro_com_sair))

        codigo = """
        escrever("antes");
        sair(42);
        escrever("depois");
        """
        res, saida = _executar(codigo, capsys)
        assert res.encerrado_por_sair is True
        assert res.codigo_saida == 42
        assert saida == "antes"

        # Tambem funciona quando lancada dentro de callback em mapear()
        res2, _ = _executar("escrever([7].mapear(sair));", capsys)
        assert res2.encerrado_por_sair is True
        assert res2.codigo_saida == 7

    def test_recebe_argumentos_por_parametro(self, monkeypatch, capsys):
        original = Builtins.registro

        def registro_com_args(argumentos=None):
            tabela = original()
            tabela["argumentos"] = lambda: list(argumentos or [])
            return tabela

        monkeypatch.setattr(Builtins, "registro", staticmethod(registro_com_args))

        mod = compilar_codigo("escrever(argumentos());")
        res = GVM().executar(mod, argumentos=["--modo", "demo"])
        assert res.argumentos == ["--modo", "demo"]
        assert capsys.readouterr().out.strip() == "['--modo', 'demo']"


class TestRastreioMatrizEErros:
    def test_rastreio_matriz_nao_muda_resultado(self, capsys):
        codigo = """
[bloco]
  [sobrescrita]
    [nivel="ontologico"]
    [clave="ciencia"]
    [ont="acao"]
  [/sobrescrita]
  ¡codigo!
    Int x = 6 * 7;
    escrever(x);
  !/codigo!
[/bloco]
"""
        mod = compilar_codigo(codigo)
        r1 = GVM(rastrear=False).executar(mod)
        s1 = capsys.readouterr().out.strip()
        r2 = GVM(rastrear=True).executar(mod)
        s2 = capsys.readouterr().out.strip()

        assert s1 == s2 == "42"
        assert r1.env.get("x") == r2.env.get("x") == 42
        assert r1.rastro == []
        assert len(r2.rastro) > 0
        assert any(c.ontologia == 9 and c.campo == 2 for c in r2.contagem_coordenadas)

    @pytest.mark.parametrize(
        "codigo, padrao",
        [
            ("Int x = 1 / 0;", "divisao por zero"),
            ('Int x = "abc";', "tipo incompativel"),
            ("escrever(nao_existe);", "nao definida"),
            ("nao_existe();", "indefinida"),
            ("return 1;", "return fora de funcao"),
            ("quebra;", "break fora de laco"),
            ("continua;", "continue fora de laco"),
            ("Array a = [1]; escrever(a[5]);", "fora dos limites"),
            ('Object o = {"a": 1}; escrever(o["b"]);', "nao existe no objeto"),
            ('String s = "oi"; s[0] = "a";', "String nao pode ser alterada"),
            ("Object o = {}; escrever(o.__class__);", "nao permitido"),
            ("Int x = 5; para (Int i : x) { escrever(i); }", "nao e iteravel"),
        ],
    )
    def test_erros_de_execucao_sem_excecao_crua(self, codigo, padrao):
        with pytest.raises(GuruDevError, match=padrao):
            _executar(codigo)
