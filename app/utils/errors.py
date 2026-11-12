class AppError(Exception):
    # TODO define error
    pass


class ValidationError(AppError):
    # TODO define error
    pass


class PermissionDenied(AppError):
    # TODO define error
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
