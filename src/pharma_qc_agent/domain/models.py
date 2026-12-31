from dataclasses import dataclass

ESTADOS_VALIDOS = {
    "APTO",
    "RECHAZADO",
    "CUARENTENA",
    "CUARENTENA REANALISIS",
    "CUARENTENA MUESTREADO",
}

def normalizar_estado(estado: str) -> str:
    limpio = (estado or "").strip().upper()
    mapa = {
        "C": "CUARENTENA",
        "CUARENTENA MUEST.": "CUARENTENA MUESTREADO",
    }
    return mapa.get(limpio, limpio)

@dataclass(frozen=True)
class RegistroDroga:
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
class SolicitudAnalisisPropuesta:
    codigo_etiqueta: str
    sa_nueva: str
    motivo: str
    solicitado_por: str
