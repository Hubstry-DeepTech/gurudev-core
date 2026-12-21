"""GuruDev Core v1.2.0-alpha"""

from importlib.metadata import PackageNotFoundError, version as _pkg_version

from .interpreter import GuruDevError, Interpreter
from .parser import parse
from .semantic_analyzer import SemanticAnalysisResult, SemanticAnalyzer

try:
    __version__ = _pkg_version("gurudev-core")
except PackageNotFoundError:
    __version__ = "1.2.0a0"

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
