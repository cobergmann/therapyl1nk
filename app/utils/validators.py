"""P2: input validation helpers."""

from app.utils.errors import ValidationError


def validate_name(value: str) -> str:
    """
    This function trims and validates a name. Validation checks whether the name is empty, contains numbers or special characters.

    Args:
        value: the name to be validated.

    Returns:
        The trimmed and validated name.

    Raises:
        ValidationError: If the value is empty or contains invalid characters.
    """
    name = value.strip()
    if not name:
        raise ValidationError("Name cannot be empty.")
    if any(c.isdigit() for c in name):  # keep this for specifity of error message
        raise ValidationError("Name cannot contain numbers.")
    if not all(c.isalpha() or c in set(" '-") for c in name):
        raise ValidationError(
            "Name can only contain letters, spaces, apostrophes and hyphens."
        )
    if not any(c.isalpha() for c in name):
        raise ValidationError("Name must contain at least one letter.")
    return name


def validate_email(value: str) -> str:
    """
    Raises:
        ValidationError: If the value is empty or contains an invalid email.
    """
    raise NotImplementedError


def validate_mood_level(value) -> int:
    """
    Raises:
        ValidationError: If the mood level is empty or is out of range.
    """
    raise NotImplementedError


def validate_conditions(names: list[str]) -> list[str]:
    """
    Raises:
        ValidationError: If the list is empty or contains invalid conditions.
    """
    raise NotImplementedError


def validate_text(value: str, max_len: int) -> str:
    """
    Raises:
        ValidationError: If the text is empty or exceeds the maximum length.
    """
    raise NotImplementedError
