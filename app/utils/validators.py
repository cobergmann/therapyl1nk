"""Data integrity rules (P2).

Each function returns the cleaned value, or raises ValidationError with a
sentence that tells the user how to fix the input. Validators only judge what
was typed; they never force anyone to type something (optional fields are
handled by prompts.ask(optional=True)). Limits live in constants.py.

Services call these as a second line of defence (e.g. users.edit_user), and
menus pass them to prompts.ask(validator=...) so the user is asked again at once.
"""

from typing import List

from app.utils.constants import (CONDITIONS, EMAIL_MAX_LEN, MOOD_MAX, MOOD_MIN,
                                 NAME_MAX_LEN, NAME_MIN_LEN)
from app.utils.errors import ValidationError

EMAIL_PATTERN = r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$"


def validate_name(value: str) -> str:
    """A first or last name: 2-40 characters after stripping; letters (including
    accented ones such as the e in Chloé), spaces, hyphens and apostrophes only.
    Returns the stripped name.
    Message: "Names can only contain letters, spaces, hyphens and apostrophes." """
    raise NotImplementedError("P2: validate_name")


def validate_email(value: str) -> str:
    """Strip, lower-case, then match EMAIL_PATTERN (at most EMAIL_MAX_LEN characters).
    Returns the cleaned address.
    Message: "That doesn't look like an email address (example: name@example.com)." """
    raise NotImplementedError("P2: validate_email")


def validate_mood_level(value) -> int:
    """A whole number from 1 to 6, given as an int or as text such as "3".
    Message: "Please type a number from 1 to 6." """
    raise NotImplementedError("P2: validate_mood_level")


def validate_conditions(names: List[str]) -> List[str]:
    """Every item must be in constants.CONDITIONS (no free text). Returns the list
    without duplicates, in the order given."""
    raise NotImplementedError("P2: validate_conditions")


def validate_text(value: str, max_len: int) -> str:
    """Strip and check the length. An empty string passes (optional fields).
    Message: "Please keep it to <max_len> characters or fewer." """
    raise NotImplementedError("P2: validate_text")
