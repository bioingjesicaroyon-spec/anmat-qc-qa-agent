class DomainError(Exception):
    """Error base de dominio."""

class DrogaNotFoundError(DomainError):
    """No se encontro la droga o lote solicitado."""

class HumanApprovalRequiredError(DomainError):
    """Se requiere aprobacion humana antes de escribir datos."""
