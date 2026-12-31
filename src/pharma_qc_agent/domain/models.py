"""Modelos y reglas puras de dominio para QC/QA farmacéutico."""

from dataclasses import dataclass

ESTADOS_VALIDOS = frozenset(
    {
        "APTO",
        "RECHAZADO",
        "CUARENTENA",
        "CUARENTENA REANALISIS",
        "CUARENTENA MUESTREADO",
    }
)

_MAPA_ESTADOS = {
    "C": "CUARENTENA",
    "CUARENTENA MUEST.": "CUARENTENA MUESTREADO",
}


def normalizar_estado(estado: str | None) -> str:
    """Normaliza etiquetas de estado de análisis a valores canónicos."""
    limpio = (estado or "").strip().upper()
    return _MAPA_ESTADOS.get(limpio, limpio)


@dataclass(frozen=True)
class RegistroDroga:
    """Representa una fila normalizada del relevamiento de drogas."""

    codigo_etiqueta: str
    sa: str
    producto: str
    lote: str | None
    estado: str
    stock_actual: float
    fecha_vencimiento_lote: str | None
    fecha_vencimiento_sa: str | None
    proveedor: str


@dataclass(frozen=True)
class CitaNormativa:
    """Referencia verificable a un fragmento normativo (ej. ANMAT Anexo 1)."""

    doc_name: str
    page: int
    chunk_id: str
    excerpt: str
    score: float = 0.0

    def formato_cita(self) -> str:
        return f"[{self.doc_name}, p. {self.page}]"


@dataclass(frozen=True)
class SolicitudAnalisisPropuesta:
    """Propuesta de escritura sujeta a aprobación humana (HITL)."""

    codigo_etiqueta: str
    sa_nueva: str
    motivo: str
    solicitado_por: str
