"""The only module that converts between strings and dates (see schema.md).

Stored formats, naive local time, no time zones:
    date       "YYYY-MM-DD"            e.g. "2026-11-09"
    date-time  "YYYY-MM-DDTHH:MM:SS"   e.g. "2026-11-12T14:00:00"

Call these through the module (dates.now(), not "from ... import now"), so that
tests can freeze the clock by patching app.utils.dates.now and .today.
Parsing uses fromisoformat(), never strptime().
"""

from datetime import date, datetime, time, timedelta
from typing import Tuple, Union

DateOrDateTime = Union[date, datetime]


def now() -> datetime:
    """The current local date and time, to the second."""
    return datetime.now().replace(microsecond=0)


def today() -> date:
    """Today's local date."""
    return date.today()


def now_str() -> str:
    """now() as a stored string, e.g. "2026-11-09T21:14:00"."""
    return to_str(now())


def today_str() -> str:
    """today() as a stored string, e.g. "2026-11-09"."""
    return to_str(today())


def to_str(value: DateOrDateTime) -> str:
    """date -> "YYYY-MM-DD"; datetime -> "YYYY-MM-DDTHH:MM:SS"."""
    if isinstance(value, datetime):   # test this first: a datetime is also a date
        return value.isoformat(timespec="seconds")
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Expected a date or datetime, got {type(value).__name__}")


def parse_date(text: str) -> date:
    """"2026-11-09" -> date. Raises ValueError for anything else, including
    impossible dates such as "2026-02-30"."""
    return date.fromisoformat(text.strip())


def parse_datetime(text: str) -> datetime:
    """"2026-11-12T14:00:00" -> datetime. Raises ValueError if it is not valid."""
    return datetime.fromisoformat(text.strip())


def week_start(value: DateOrDateTime) -> date:
    """The Monday of the week that contains value."""
    day = value.date() if isinstance(value, datetime) else value
    return day - timedelta(days=day.weekday())


def week_bounds(value: DateOrDateTime) -> Tuple[datetime, datetime]:
    """(Monday 00:00, next Monday 00:00) for the week that contains value.
    A moment t is in that week when start <= t < end."""
    start = datetime.combine(week_start(value), time())
    return start, start + timedelta(days=7)


def human(value: DateOrDateTime) -> str:
    """"Thu 12 Nov 2026 14:00" for a datetime, "Thu 12 Nov 2026" for a date."""
    if isinstance(value, datetime):
        return value.strftime("%a %d %b %Y %H:%M")
    return value.strftime("%a %d %b %Y")


def human_short(value: DateOrDateTime) -> str:
    """"Thu 12 Nov 14:00" (no year), for tables and one-line messages."""
    if isinstance(value, datetime):
        return value.strftime("%a %d %b %H:%M")
    return value.strftime("%a %d %b")
