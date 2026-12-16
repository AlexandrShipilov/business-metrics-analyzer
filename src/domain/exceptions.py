class DomainError(Exception):
    """Базовое доменное исключение."""

class ValidationError(DomainError):
    def __init__(self, message: str, field: str | None = None):
        self.field = field
        super().__init__(message)

class NotFoundError(DomainError):
    pass

class ConflictError(DomainError):
    pass

class ExternalServiceError(DomainError):
    pass
