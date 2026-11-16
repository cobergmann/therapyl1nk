"""P2: input validation helpers."""

import re
from app.utils.errors import ValidationError


def validate_name(value: str) -> str:
    """
    This function trims and validates a name.

    Validation checks whether the name is empty, contains numbers or special characters.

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
    if any(c.isdigit() for c in name):  # keep this for specificity of error message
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
    This function trims and validates an email.

    Trimming removes leading and trailing whitespaces and lowercases the email string.
    Validation checks whether the email has all three of its components and follows
    established rules. A valid email cannot be empty.

    Args:
        value: the email to be validated.

    Returns:
        The trimmed and validated email.

    Raises:
        ValidationError: If the value is empty or contains an invalid email.
    """
    email = value.strip().lower()

    if not email:
        raise ValidationError("Email cannot be empty.")

    if len(email) > 320:
        raise ValidationError("Email address must not exceed 320 characters.")

    try:
        local_part, domain_part = email.split("@")
    except ValueError:
        # raise from None to break the traceback chain
        raise ValidationError("Email must have a single @ symbol.") from None

    if not local_part or len(local_part) > 64:
        raise ValidationError("Email username must be between 1 and 64 characters.")

    # DISCLAIMER: This regex has been composed by AI
    local_rx = re.compile(r"\A[a-z0-9_+-]+(?:\.[a-z0-9_+-]+)*\Z")
    if not local_rx.match(local_part):
        raise ValidationError(
            "Email username can only contain ASCII letters, numbers, hyphens, underscores, "
            "pluses, and single non-leading/trailing dots."
        )
    # DISCLAIMER: This regex has been composed by AI
    domain_rx = re.compile(r"\A(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}\Z")
    if len(domain_part) > 255 or not domain_rx.match(domain_part):
        raise ValidationError("Email domain is invalid.")

    return email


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
