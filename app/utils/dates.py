# TODO add docstrings and implement functions

from datetime import date, datetime


def now_str() -> str:
    raise NotImplementedError


def today_str() -> str:
    raise NotImplementedError


def to_str(dt: datetime) -> str:
    raise NotImplementedError


def from_str(s: str) -> datetime:
    raise NotImplementedError


def week_start(d: date) -> date:
    raise NotImplementedError


def human(dt: datetime) -> str:
    raise NotImplementedError
