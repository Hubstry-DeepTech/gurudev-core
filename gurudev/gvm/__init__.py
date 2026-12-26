"""GVM — Carregador seguro e Maquina Virtual da linguagem GuruDev."""

from .carregador import (
    LIMITES_PADRAO,
    ErroCarregamentoGurub,
    LimitesCarregador,
    carregar_gurub,
    carregar_gurub_bytes,
    carregar_gurub_texto,
)
from .vm import GVM, QuadroChamada, ResultadoExecucao

__all__ = [
    "ErroCarregamentoGurub",
    "GVM",
    "LIMITES_PADRAO",
    "LimitesCarregador",
    "QuadroChamada",
    "ResultadoExecucao",
    "carregar_gurub",
    "carregar_gurub_bytes",
    "carregar_gurub_texto",
]
