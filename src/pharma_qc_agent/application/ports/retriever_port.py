"""Contrato de recuperación documental híbrida con citas."""

from typing import Protocol

from pharma_qc_agent.domain.models import CitaNormativa


class RetrieverPort(Protocol):
    def buscar_normativa(self, query: str, k: int = 4) -> list[CitaNormativa]: ...
