"""
GuruDev — instancia de classe em tempo de execucao.

A identidade da instancia (a classe a que pertence) e uma propriedade
explicita do objeto, e nao uma convencao sobre dicionarios. E sobre
essa identidade que a camada semantica (entidade = classe + semantica)
devera se apoiar.
"""


class EspacoDeClasse(dict):
    """Definicao interna de uma classe (metodos, atributos, ambiente).

    Tipo proprio para nao se confundir com um Object do programa.
    """

    def __deepcopy__(self, memo):
        # Copiar uma instancia (caso ABL) nao cria outra classe.
        return self

    def linhagem(self):
        """A propria classe, a mae, a mae da mae... (da filha para a mae)."""
        classe = self
        while classe is not None:
            yield classe
            classe = classe.get("__mae__")

    def metodo(self, nome):
        """(definicao, classe que a declarou), ou (None, None)."""
        for classe in self.linhagem():
            if nome in classe["__metodos__"]:
                return classe["__metodos__"][nome], classe
        return None, None

    def atributos(self):
        """{nome: (declaracao, classe que a escreveu)}, os da mae primeiro.

        Atributo redeclarado na filha vale com o valor inicial dela.
        """
        todos = {}
        for classe in reversed(list(self.linhagem())):
            for decl in classe["__atributos__"]:
                todos[decl.nome] = (decl, classe)
        return todos

    def eh(self, outra):
        """True se for a outra classe, descender dela ou a implementar."""
        pendentes, vistas = [self], set()
        while pendentes:
            classe = pendentes.pop()
            if classe is outra:
                return True
            if id(classe) in vistas:
                continue
            vistas.add(id(classe))
            if classe.get("__mae__") is not None:
                pendentes.append(classe["__mae__"])
            pendentes.extend(classe.get("__interfaces__", ()))
        return False


class FuncaoValor:
    """Funcao usada como valor: guardada, passada ou devolvida.

    Leva junto o ambiente em que foi definida, por isso continua enxergando
    as variaveis de la. Funcao nativa tem `nativa` e nao tem `definicao`.
    """

    def __init__(self, nome, definicao=None, ambiente=None, nativa=None):
        self.nome = nome
        self.definicao = definicao
        self.ambiente = ambiente
        self.nativa = nativa

    def __eq__(self, outra):
        return (
            isinstance(outra, FuncaoValor)
            and self.definicao is outra.definicao
            and self.ambiente is outra.ambiente
            and self.nativa is outra.nativa
        )

    def __hash__(self):
        return hash((id(self.definicao), id(self.ambiente), id(self.nativa)))

    def __deepcopy__(self, memo):
        # Copiar um valor (caso ABL) nao pode duplicar o ambiente de definicao.
        return self

    def __repr__(self):
        return f"<funcao {self.nome}>"


class Instancia:
    """Objeto criado a partir de uma classe GuruDev."""

    def __init__(self, classe, definicao, atributos=None):
        self.classe = classe  # nome da classe, ex.: "Empresa"
        self.definicao = definicao  # namespace da classe (metodos, atributos)
        self.atributos = dict(atributos or {})

    def metodo(self, nome):
        """(definicao, classe que a declarou), ou (None, None)."""
        return self.definicao.metodo(nome)

    def __repr__(self):
        attrs = ", ".join(f"{k}={v!r}" for k, v in self.atributos.items())
        return f"<{self.classe} {{{attrs}}}>"


class Modulo:
    """Arquivo .guru carregado por `importar "caminho.guru" como nome;`.

    Os nomes do modulo ficam no ambiente dele; quem importa os alcanca por
    `nome.membro`. O modulo e somente leitura para quem o importa.
    """

    def __init__(self, nome, caminho, ambiente):
        self.nome = nome
        self.caminho = caminho
        self.ambiente = ambiente

    def __deepcopy__(self, memo):
        # Copiar um valor (caso ABL) nao recarrega nem duplica o modulo.
        return self

    def __repr__(self):
        return f"<modulo {self.nome}>"
