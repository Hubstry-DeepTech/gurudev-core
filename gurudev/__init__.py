"""GuruDev Core"""

from importlib.metadata import PackageNotFoundError, version as _versao_pacote

from .parser import parse
from .interpreter import Interpreter, GuruDevError
from .sistema import Permissoes
from .compilador import compilar_fonte
from .gvm import GVM
from .semantic_analyzer import SemanticAnalyzer, SemanticAnalysisResult

# Fonte unica da versao: pyproject.toml, lido do pacote instalado.
try:
    __version__ = _versao_pacote("gurudev-core")
except PackageNotFoundError:
    __version__ = "0+local"

__all__ = [
    "__version__",
    "parse",
    "Interpreter",
    "GuruDevError",
    "Permissoes",
    "SemanticAnalyzer",
    "SemanticAnalysisResult",
    "interpretar",
    "compilar_fonte",
    "GVM",
]


def interpretar(codigo, debug=False, permissoes=None, argumentos=None):
    """Parseia e interpreta codigo GuruDev.

    Sem `permissoes`, o programa nao le, nao grava e nao importa arquivos.
    """
    ast = parse(codigo, debug=debug)
    return Interpreter(permissoes=permissoes, argumentos=argumentos).interpretar(ast)
