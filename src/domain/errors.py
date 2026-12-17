class DomainError(Exception):
    """Base class for every rule violation raised by the domain layer."""


class NotFoundError(DomainError):
    """A requested board, column or task does not exist."""


class ValidationError(DomainError):
    """The operation contradicts the current state of the aggregate."""
