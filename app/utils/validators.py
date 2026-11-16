"""P2: input validation helpers."""

import re
from app.utils.errors import ValidationError
from app.utils.constants import MOOD_LEVELS, CONDITIONS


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
    if not value:
        raise ValidationError("Name cannot be empty.")

    name = value.strip()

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
    if not value:
        raise ValidationError("Email cannot be empty.")

    email = value.strip().lower()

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


def validate_mood_level(value: str) -> int:
    """
    This function validates a mood level and returns it as an int.

    Mood levels range from 1 to 6. They cannot be outside of this range or empty.

    Args:
        value: the mood level to be validated

    Returns:
        The validated mood level.

    Raises:
        ValidationError: If the mood level is empty or is out of range.
    """

    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError("Mood level cannot be empty.")

    try:
        mood_level = int(value)
    except ValueError:
        raise ValidationError("Please enter a whole number.") from None

    if mood_level not in MOOD_LEVELS.keys():
        raise ValidationError(
            f"Please enter a whole number between {min(MOOD_LEVELS.keys())} and {max(MOOD_LEVELS.keys())}."
        )

    return mood_level


def validate_conditions(names: list[str]) -> list[str]:
    """
    This function validates whether every condition in a list is valid and removes duplicates.

    The application keeps a list of recognized conditions in constants.py to check validity.
    For duplicates, only the first occurence is kept.

    Args:
        names: a list of strings containing the condition(s) of a patient.

    Returns:
        The validated list of strings.

    Raises:
        ValidationError: If the list is empty or contains invalid conditions.
    """

    if len(names) == 0:
        raise ValidationError("List of conditions cannot be empty.")

    validated_conditions = list()
    _CONDITIONS_BY_LOWER = {c.lower(): c for c in CONDITIONS}

    for condition in names:
        if not condition:
            ValidationError("A condition cannot be empty.")
        canonical = _CONDITIONS_BY_LOWER.get(condition.strip().lower())
        if canonical is None:
            raise ValidationError(f"'{condition}' is not a recognised condition.")
        if canonical not in validated_conditions:
            validated_conditions.append(canonical)
    return validated_conditions


def validate_text(value: str, max_len: int) -> str:
    """
    Raises:
        ValidationError: If the text is empty or exceeds the maximum length.
    """
    raise NotImplementedError
