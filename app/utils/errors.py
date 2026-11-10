"""Error classes shared by the whole application (see schema.md, "Errors").

Services raise an AppError subclass whose message is a plain sentence meant for
the user. Menus catch AppError and print it with the [x] prefix, so the user
never sees a traceback. Services never print and never call input().
"""


class AppError(Exception):
    """Base class for all business errors. The message is shown to the user,
    so write it as a plain sentence."""


class ValidationError(AppError):
    """Bad format or value: an impossible date, a mood of 7, a made-up condition."""


class PermissionDenied(AppError):
    """Not allowed: disabled account, wrong role, not your patient."""


class NotFound(AppError):
    """A user, appointment or other record does not exist (any more)."""


class AlreadyExists(AppError):
    """Mood already logged today, slot already taken, same allocation again."""


class InvalidState(AppError):
    """The record's state does not allow this, e.g. confirming a cancelled appointment."""


class AuthError(AppError):
    """Wrong username or password."""


class DataFileError(AppError):
    """A data file is damaged, unreadable or cannot be written. The message tells
    the user to run 'python main.py --reset'."""
