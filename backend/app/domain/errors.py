class DomainError(Exception):
    code = "domainError"

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code


class NotFoundError(DomainError):
    code = "notFound"


class ValidationError(DomainError):
    code = "validationError"


class ForbiddenError(DomainError):
    code = "forbidden"


class ConflictError(DomainError):
    code = "conflict"


class UnauthorizedError(DomainError):
    code = "unauthorized"


class RateLimitError(DomainError):
    code = "tooManyAttempts"
