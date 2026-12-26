"""O macOS nao permite limitar memoria; os testes aceitam isso de forma explicita."""

import sys

import pytest


@pytest.fixture(autouse=True)
def _execucao_no_macos(monkeypatch):
    if sys.platform == "darwin":
        monkeypatch.setenv("GURU_SEM_LIMITE_DE_MEMORIA", "1")
