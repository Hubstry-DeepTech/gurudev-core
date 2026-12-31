"""Erros da linguagem GuruDev, em modulo proprio para evitar import circular."""


class GuruDevError(Exception):
    """Erro da linguagem. `linha` e `arquivo` indicam onde o programa falhou.

    A mensagem (`str(erro)`) nao muda com a localizacao; quem quiser o texto
    completo usa `localizado()`.
    """

    linha = None
    arquivo = None
    # Falso so no estouro de recursao, que `tentar`/`capturar` nao capturam.
    capturavel = True

    def onde(self) -> str:
        """Texto como "prog.guru, linha 3", ou vazio se nao ha localizacao."""
        partes = []
        if self.arquivo:
            partes.append(str(self.arquivo))
        if self.linha:
            partes.append(f"linha {self.linha}")
        return ", ".join(partes)

    def localizado(self) -> str:
        """Mensagem precedida de arquivo e linha, quando conhecidos."""
        onde = self.onde()
        return f"{onde}: {self}" if onde else str(self)


def estouro_de_recursao(mensagem="profundidade maxima de recursao excedida"):
    """Erro de recursao ou de pilha esgotada: encerra o programa mesmo dentro
    de `tentar`, porque o estado do interpretador nao e mais confiavel."""
    erro = GuruDevError(mensagem)
    erro.capturavel = False
    return erro


def marcar_defeito_interno(erro):
    """Marca uma excecao do Python que saiu de uma funcao do programa chamada
    pela biblioteca (mapear, filtrar). Ver `eh_defeito_interno`."""
    erro.defeito_interno = True
    return erro


def eh_defeito_interno(erro):
    """A excecao veio do interpretador, e nao dos argumentos da nativa: deve
    seguir como esta, sem virar erro da linguagem."""
    return getattr(erro, "defeito_interno", False)


class SaidaPrograma(BaseException):
    """O programa chamou sair(codigo). Nao e erro: encerra a execucao.

    Deriva de BaseException para atravessar os `except Exception` do
    interpretador (blocos de compensacao, biblioteca padrao) sem ser tratada
    como falha. `Interpreter.interpretar` a recolhe em `codigo_saida`.
    """

    def __init__(self, codigo=0):
        super().__init__(codigo)
        self.codigo = codigo
