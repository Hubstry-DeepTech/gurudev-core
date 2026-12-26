"""Importacao de modulos: importar "caminho.guru" como nome; (LING-07)."""

import pytest

from gurudev import GuruDevError, Interpreter, Permissoes, interpretar, parse
from gurudev.instancia import Modulo


def _projeto(tmp_path, **arquivos):
    for nome, texto in arquivos.items():
        destino = tmp_path / nome.replace("__", "/")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
    return tmp_path


def _rodar(caminho, **opcoes):
    opcoes.setdefault("permissoes", Permissoes.todas())
    interp = Interpreter(**opcoes)
    interp.executar_arquivo(str(caminho))
    return interp


GEO = """
constante Float PI2 = 6.28;
Int _reservado = 7;
Int contador = 0;
classe Ponto {
    Float x = 0.0;
    funcao iniciar(Float x) { this.x = x; }
    funcao dobro() -> Float { retorna this.x * 2; }
}
funcao somar(Int a, Int b) -> Int { retorna a + b; }
funcao proximo() -> Int { contador = contador + 1; retorna contador; }
escrever("geo carregado");
"""


def test_importa_funcao_classe_e_variavel(tmp_path, capsys):
    raiz = _projeto(
        tmp_path,
        lib__geo=GEO,
        principal="""
importar "lib/geo.guru" como geo;
escrever(geo.somar(2, 3));
geo.Ponto p = geo.Ponto(1.5);
escrever(p.dobro());
escrever(geo.PI2);
escrever(tipo_de(geo));
Funcao f = geo.somar;
escrever(f(1, 1));
""",
    )
    (raiz / "lib" / "geo").rename(raiz / "lib" / "geo.guru")
    (raiz / "principal").rename(raiz / "principal.guru")
    _rodar(raiz / "principal.guru")
    assert capsys.readouterr().out.splitlines() == [
        "geo carregado",
        "5",
        "3",
        "6.28",
        "Modulo",
        "2",
    ]


def _escrever(tmp_path, nome, texto):
    destino = tmp_path / nome
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    return destino


def test_modulo_e_carregado_uma_vez_e_guarda_estado(tmp_path, capsys):
    _escrever(tmp_path, "geo.guru", GEO)
    _escrever(
        tmp_path,
        "outro.guru",
        'importar "geo.guru" como g;\nfuncao usar() -> Int { retorna g.proximo(); }\n',
    )
    principal = _escrever(
        tmp_path,
        "principal.guru",
        'importar "geo.guru" como a;\n'
        'importar "geo.guru" como b;\n'
        'importar "outro.guru" como outro;\n'
        "escrever(a.proximo(), b.proximo(), outro.usar());\n",
    )
    interp = _rodar(principal)
    saida = capsys.readouterr().out.splitlines()
    assert saida == ["geo carregado", "1 2 3"]
    assert isinstance(interp.env.get("a"), Modulo)
    assert interp.env.get("a") is interp.env.get("b")


def test_caminho_e_relativo_ao_arquivo_que_importa(tmp_path, capsys, monkeypatch):
    _escrever(
        tmp_path, "pacote/base.guru", 'funcao ola() -> String { retorna "oi"; }\n'
    )
    _escrever(
        tmp_path,
        "pacote/meio.guru",
        'importar "base.guru" como base;\n'
        'funcao ola() -> String { retorna base.ola() + "!"; }\n',
    )
    principal = _escrever(
        tmp_path,
        "principal.guru",
        'importar "pacote/meio.guru" como meio;\nescrever(meio.ola());\n',
    )
    outra = tmp_path / "outra_pasta"
    outra.mkdir()
    monkeypatch.chdir(outra)  # a pasta atual nao interfere
    _rodar(principal)
    assert capsys.readouterr().out == "oi!\n"


def test_nomes_do_modulo_ficam_isolados(tmp_path, capsys):
    _escrever(tmp_path, "geo.guru", GEO)
    principal = _escrever(
        tmp_path,
        "principal.guru",
        'importar "geo.guru" como geo;\n'
        "Int contador = 100;\n"
        "escrever(geo.proximo(), contador, geo.contador);\n",
    )
    _rodar(principal)
    assert capsys.readouterr().out.splitlines()[-1] == "1 100 1"

    for oracao, mensagem in [
        ("escrever(somar(1, 2));", "funcao 'somar' indefinida"),
        ("escrever(PI2);", "variavel 'PI2' nao definida"),
        ("Ponto p = geo.Ponto(1.0);", "tipo 'Ponto' nao existe"),
        ("escrever(geo.inexistente);", "modulo 'geo' nao tem 'inexistente'"),
        ("geo.inexistente();", "modulo 'geo' nao tem 'inexistente'"),
        ("geo.PI2();", "nao e funcao nem classe"),
        ("escrever(geo._reservado);", "nomes iniciados por '_'"),
        ("geo.contador = 5;", "'geo' e constante"),
        ('geo = "outro";', "'geo' e constante"),
        ("escrever(geo.escrever);", "modulo 'geo' nao tem 'escrever'"),
    ]:
        arquivo = _escrever(
            tmp_path, "erro.guru", f'importar "geo.guru" como geo;\n{oracao}\n'
        )
        with pytest.raises(GuruDevError, match=mensagem) as erro:
            _rodar(arquivo)
        assert erro.value.linha == 2
        assert erro.value.arquivo == str(arquivo)


def test_heranca_e_interface_de_classe_importada(tmp_path, capsys):
    _escrever(
        tmp_path,
        "formas.guru",
        """
classe Forma {
    String nome = "forma";
    funcao area() -> Float { retorna 0.0; }
    funcao descrever() -> String { retorna this.nome + " " + this.area(); }
}
classe Mensuravel { funcao area() -> Float { retorna 0.0; } }
""",
    )
    principal = _escrever(
        tmp_path,
        "principal.guru",
        """
importar "formas.guru" como formas;
classe Quadrado extends formas.Forma implements formas.Mensuravel {
    Float lado = 1.0;
    funcao iniciar(Float lado) { this.lado = lado; this.nome = "quadrado"; }
    funcao area() -> Float { retorna this.lado * this.lado; }
}
formas.Forma f = Quadrado(3.0);
escrever(f.descrever());
""",
    )
    _rodar(principal)
    assert capsys.readouterr().out == "quadrado 9\n"

    ruim = _escrever(
        tmp_path,
        "ruim.guru",
        'importar "formas.guru" como formas;\nclasse X extends formas.Nada {}\n',
    )
    with pytest.raises(GuruDevError, match="declare 'formas.Nada' antes"):
        _rodar(ruim)


def test_importacao_circular_e_erro(tmp_path):
    a = _escrever(tmp_path, "a.guru", 'importar "b.guru" como b;\n')
    _escrever(tmp_path, "b.guru", 'importar "c.guru" como c;\n')
    _escrever(tmp_path, "c.guru", 'Int x = 1;\nimportar "a.guru" como a;\n')
    with pytest.raises(GuruDevError) as erro:
        _rodar(a)
    assert (
        str(erro.value) == "importacao circular: a.guru -> b.guru -> c.guru -> a.guru"
    )
    assert erro.value.linha == 2
    assert erro.value.arquivo.endswith("c.guru")

    proprio = _escrever(tmp_path, "eu.guru", 'importar "eu.guru" como eu;\n')
    with pytest.raises(GuruDevError, match="importacao circular: eu.guru -> eu.guru"):
        _rodar(proprio)


def test_arquivo_ausente_e_extensao_errada(tmp_path):
    ausente = _escrever(
        tmp_path, "p.guru", 'Int a = 1;\nimportar "nada.guru" como n;\n'
    )
    with pytest.raises(
        GuruDevError, match="arquivo nao encontrado: 'nada.guru'"
    ) as erro:
        _rodar(ausente)
    assert erro.value.linha == 2

    _escrever(tmp_path, "dados.txt", "Int x = 1;")
    extensao = _escrever(tmp_path, "q.guru", 'importar "dados.txt" como d;\n')
    with pytest.raises(GuruDevError, match="esperado arquivo .guru"):
        _rodar(extensao)


def test_erro_dentro_do_modulo_indica_arquivo_e_linha(tmp_path, capsys):
    modulo = _escrever(
        tmp_path,
        "calc.guru",
        "funcao dividir(Int a, Int b) -> Float {\n    retorna a / b;\n}\n",
    )
    principal = _escrever(
        tmp_path,
        "principal.guru",
        'importar "calc.guru" como calc;\nescrever(calc.dividir(1, 0));\n',
    )
    with pytest.raises(GuruDevError, match="divisao por zero") as erro:
        _rodar(principal)
    assert erro.value.arquivo == str(modulo)
    assert erro.value.linha == 2
    assert erro.value.onde() == f"{modulo}, linha 2"
    assert erro.value.localizado().endswith("divisao por zero (linha 2)")

    sintaxe = _escrever(tmp_path, "quebrado.guru", "Int x = 1;\nInt y = ;\n")
    usa = _escrever(tmp_path, "usa.guru", 'importar "quebrado.guru" como q;\n')
    with pytest.raises(GuruDevError, match="erro de sintaxe em") as erro:
        _rodar(usa)
    assert erro.value.arquivo == str(sintaxe)
    assert erro.value.linha == 2
    capsys.readouterr()


@pytest.mark.parametrize(
    "codigo",
    [
        'funcao f() { importar "geo.guru" como g; }\nf();',
        'se (verdadeiro) { importar "geo.guru" como g; }',
        'classe C { importar "geo.guru" como g; }',
    ],
)
def test_importar_so_no_nivel_do_arquivo(codigo, tmp_path):
    _escrever(tmp_path, "geo.guru", "Int x = 1;\n")
    arquivo = _escrever(tmp_path, "p.guru", codigo)
    with pytest.raises(GuruDevError, match="so pode aparecer no nivel do arquivo"):
        _rodar(arquivo)


def test_importar_dentro_de_bloco_do_arquivo(tmp_path, capsys):
    _escrever(tmp_path, "geo.guru", "funcao um() -> Int { retorna 1; }\n")
    arquivo = _escrever(
        tmp_path,
        "p.guru",
        '[bloco]\n¡codigo!\nimportar "geo.guru" como g;\nescrever(g.um());\n'
        "!/codigo!\n[/bloco]\n",
    )
    _rodar(arquivo)
    assert capsys.readouterr().out == "1\n"


def test_sintaxe_da_importacao(capsys):
    assert parse('importar "a.guru" como a;') is not None
    assert parse('importa "a.guru" como a;') is None
    assert parse('importar "a.guru" com a;') is None
    assert parse('importar "a.guru" como;') is None
    assert "importar" in capsys.readouterr().out


def test_importar_e_como_continuam_validos_como_nomes(capsys):
    interpretar("Int importar = 1; Int como = 2; escrever(importar + como);")
    assert capsys.readouterr().out == "3\n"


def test_uso_embutido_nao_importa_sem_permissao(tmp_path):
    _escrever(tmp_path, "geo.guru", "Int x = 1;\n")
    principal = _escrever(tmp_path, "p.guru", 'importar "geo.guru" como g;\n')
    with pytest.raises(GuruDevError, match="permissao de importacao"):
        _rodar(principal, permissoes=None)
    with pytest.raises(GuruDevError, match="permissao de importacao"):
        _rodar(principal, permissoes=Permissoes(ler=True, gravar=True))
    _rodar(principal, permissoes=Permissoes(importar=True))


def test_raiz_limita_as_importacoes(tmp_path):
    fora = _escrever(tmp_path, "fora/segredo.guru", "Int x = 1;\n")
    principal = _escrever(
        tmp_path, "dentro/p.guru", 'importar "../fora/segredo.guru" como s;\n'
    )
    permissoes = Permissoes.todas(raiz=str(tmp_path / "dentro"))
    with pytest.raises(GuruDevError, match="fora da pasta permitida"):
        _rodar(principal, permissoes=permissoes)
    assert fora.exists()


def test_sem_arquivo_principal_o_caminho_parte_da_pasta_atual(
    tmp_path, capsys, monkeypatch
):
    _escrever(tmp_path, "geo.guru", "funcao um() -> Int { retorna 1; }\n")
    monkeypatch.chdir(tmp_path)
    interpretar(
        'importar "geo.guru" como g; escrever(g.um());',
        permissoes=Permissoes(importar=True),
    )
    assert capsys.readouterr().out == "1\n"
