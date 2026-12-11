class AppError(Exception):
    pass


class ValidationError(AppError):
    """Invalid input."""

    pass


class PermissionDenied(AppError):
    """User does not have permission."""

    pass


class NotFound(AppError):
    """The record does not exist (any more)."""

    pass


class AlreadyExists(AppError):
    """The record already exists."""

    pass


class InvalidState(AppError):
    """Not possible in the record's current state."""

    pass


class AuthError(AppError):
    """Wrong username or password."""

    pass


class DataFileError(AppError):
    """A data file is damaged and cannot be read."""

    pass
