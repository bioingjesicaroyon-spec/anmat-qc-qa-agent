"""Excepciones puras de dominio (sin dependencias externas)."""


class DomainError(Exception):
    """Error base de dominio."""


class DrogaNotFoundError(DomainError):
    """No se encontró la droga, SA o lote solicitado."""


class HumanApprovalRequiredError(DomainError):
    """Se requiere confirmación humana antes de ejecutar una escritura."""
