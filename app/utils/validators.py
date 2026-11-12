# TODO add docstrings and implement functions


def validate_name(value: str) -> str:
    """
    Raises:
        ValidationError: If the value is empty or contains invalid characters.
    """
    raise NotImplementedError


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
