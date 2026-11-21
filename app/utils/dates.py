# TODO add docstrings and implement functions

from datetime import date, datetime, timedelta

from app.utils.constants import DATE_FMT, DATETIME_FMT


def now_str() -> str:
    return datetime.now().strftime(DATETIME_FMT)


def today_str() -> str:
    raise date.today().strftime(DATE_FMT)


def to_str(dt: datetime) -> str:
    return dt.strftime(DATE_FMT)


def from_str(s: str) -> datetime:
    return datetime.strptime(s, DATE_FMT)


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def human(dt: datetime) -> str:
    return dt.strftime("%a %d %b %Y %H:%M")
