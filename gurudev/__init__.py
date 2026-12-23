"""GuruDev Core v1.2.0-alpha"""

from importlib.metadata import PackageNotFoundError, version as _versao_pacote

from .parser import parse
from .interpreter import Interpreter, GuruDevError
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
    "SemanticAnalyzer",
    "SemanticAnalysisResult",
    "interpretar",
]


def interpretar(codigo, debug=False):
    """Parseia e interpreta codigo GuruDev."""
    ast = parse(codigo, debug=debug)
    return Interpreter().interpretar(ast)
