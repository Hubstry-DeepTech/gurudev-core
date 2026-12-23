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
        """Retorna a DefinicaoFuncao do metodo, ou None."""
        return self.definicao.get("__metodos__", {}).get(nome)

    def __repr__(self):
        attrs = ", ".join(f"{k}={v!r}" for k, v in self.atributos.items())
        return f"<{self.classe} {{{attrs}}}>"
