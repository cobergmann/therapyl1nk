"""P2: input validation helpers."""

import re
from datetime import date

from app.utils.errors import ValidationError
from app.utils.constants import MOOD_LEVELS, CONDITIONS
from app.utils.dates import date_from_str

_CONDITIONS_BY_LOWER = {c.lower(): c for c in CONDITIONS}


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
        ValidationError: If the mood level is not a whole number, empty or is out of range.
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError("Mood level cannot be empty.")

    levels = MOOD_LEVELS.keys()
    return validate_int(value, min(levels), max(levels))


def validate_conditions(names: list[str]) -> list[str]:
    """
    This function validates whether every (medical) condition in a list is valid and removes duplicates.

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

    for condition in names:
        if not condition:
            raise ValidationError("A condition cannot be empty.")
        canonical = _CONDITIONS_BY_LOWER.get(condition.strip().lower())
        if canonical is None:
            raise ValidationError(f"'{condition}' is not a recognised condition.")
        if canonical not in validated_conditions:
            validated_conditions.append(canonical)
    return validated_conditions


def validate_text(value: str, max_len: int) -> str:
    """
    This function validates that a text is not exceeding a maximum length.

    Args:
        value: the text string to be validated.
        max_len: the maximum allowed length of the text string.

    Returns:
        The validated string.

    Raises:
        ValidationError: If the text exceeds the maximum length.
    """
    text = value.strip()

    if max_len < 0:
        raise ValidationError("The maximum length of a string must be positive.")

    if len(text) > max_len:
        raise ValidationError(
            f"The text cannot exceed a length of {max_len} characters."
        )
    return text


def validate_int(value: str, lo: int | None = None, hi: int | None = None) -> int:
    """This function validates that an integer is within a given range.

    Args:
        value: the integer to be validated.
        lo: the lower bound of the range.
        hi: the upper bound of the range.

    Returns:
        The validated integer.

    Raises:
        ValidationError: If the integer is not a whole number or out of range."""
    try:
        integer = int(value)
    except (ValueError, TypeError):
        raise ValidationError("Please enter a whole number.") from None

    if (lo is not None and integer < lo) or (hi is not None and integer > hi):
        if lo is not None and hi is not None:
            raise ValidationError(f"Please enter a number between {lo} and {hi}.")
        elif lo is not None:
            raise ValidationError(f"Please enter a number equal to or higher {lo}.")
        else:
            raise ValidationError(f"Please enter a number equal to or lower {hi}.")

    return integer


def validate_date(value: str) -> date:
    """This function validates that a date is in format YYYY-MM-DD and returns a given date.

    Args:
        value: the date to be validated.

    Returns:
        The validated date.

    Raises:
        ValidationError: If the value cannot be converted to a date."""
    try:
        return date_from_str(value.strip())
    except ValueError:
        raise ValidationError("Please enter dates as YYYY-MM-DD.") from None
