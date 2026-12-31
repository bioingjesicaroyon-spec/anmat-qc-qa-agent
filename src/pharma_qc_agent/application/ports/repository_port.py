"""Contrato de persistencia para relevamiento de drogas y solicitudes."""

from typing import Protocol

from pharma_qc_agent.domain.models import RegistroDroga, SolicitudAnalisisPropuesta


class RepositoryPort(Protocol):
    def buscar_por_sa(self, sa: str, limit: int = 10) -> list[RegistroDroga]: ...
    def buscar_droga(self, query: str, limit: int = 10) -> list[RegistroDroga]: ...
    def obtener_estado_sa(self, sa: str) -> RegistroDroga | None: ...
    def registrar_solicitud_analisis(
        self,
        propuesta: SolicitudAnalisisPropuesta,
        aprobado_por: str,
    ) -> int: ...
