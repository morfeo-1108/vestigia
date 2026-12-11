"""Errores de dominio. Cada regla de integridad tiene su propio error."""


class DomainError(Exception):
    """Base de todos los errores de reglas forenses."""


class ChainBrokenError(DomainError):
    """La cadena de la bitacora fue alterada, reordenada o tiene huecos."""


class HashMismatchError(DomainError):
    """Un hash calculado no coincide con el registrado."""


class EvidenceTamperingError(DomainError):
    """La evidencia cambio entre dos verificaciones."""


class ApprovalRequiredError(DomainError):
    """Se intento avanzar una fase sin la aprobacion del perito."""


class NotAuthorizedError(DomainError):
    """El actor no puede realizar esta accion (p. ej. un agente intentando aprobar)."""


class AuthenticationError(DomainError):
    """No se pudo verificar la identidad de quien aprueba."""


class UnpinnedImageError(DomainError):
    """La imagen de la herramienta no esta referenciada por un digest sha256 valido."""


class ToolNotValidatedError(DomainError):
    """La herramienta no esta en el catalogo, no tiene digest o no esta validada."""


class ToolExecutionError(DomainError):
    """La herramienta no pudo ejecutarse o excedio el tiempo limite."""


class OutputLimitExceededError(ToolExecutionError):
    """La herramienta produjo mas salida de la permitida."""


class UnsafeOutputError(DomainError):
    """El directorio de salida contiene enlaces simbolicos o archivos especiales."""
