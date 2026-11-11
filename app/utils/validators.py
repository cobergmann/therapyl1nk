# TODO add docstrings and implement functions

from datetime import date, datetime


def validate_name(value: str) -> str:
    raise NotImplementedError


def validate_email(value: str) -> str:
    raise NotImplementedError


def validate_mood_level(value) -> int:
    raise NotImplementedError


def validate_conditions(names: list[str]) -> list[str]:
    raise NotImplementedError


def validate_text(value: str, max_len: int) -> str:
    raise NotImplementedError


def parse_date(value: str) -> date:
    raise NotImplementedError


def parse_datetime(value: str) -> datetime:
    raise NotImplementedError
