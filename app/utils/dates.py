"""P2: date and time helpers."""

from datetime import date, datetime, timedelta

from app.utils.constants import DATE_FMT, DATETIME_FMT


def now_str() -> str:
    """This function gives the current timestamp as a string.

    Returns:
        The current timestamp as a string in format YYYY-MM-DDTHH:MM.

    """
    return datetime.now().strftime(DATETIME_FMT)


def today_str() -> str:
    """This function gives the current date as a string.

    Returns:
        The current date as a string in format YYYY-MM-DD.

    """
    return date.today().strftime(DATE_FMT)


def datetime_to_str(dt: datetime) -> str:
    """This function converts a timestamp into a string.

    Args:
        dt: the datetime object to be stringified.

    Returns:
        The datetime object as a string in format YYYY-MM-DDTHH:MM.

    """
    return dt.strftime(DATETIME_FMT)


def date_from_str(s: str) -> date:
    """This function transforms a string into a date object.

    Args:
        s: the date in format YYYY-MM-DD.

    Returns:
        The given date as a date object.
    """
    return datetime.strptime(s, DATE_FMT).date()


def datetime_from_str(s: str) -> datetime:
    """This function transforms a string into a datetime object.

    Args:
        s: the timestamp in format YYYY-MM-DDTHH:MM.

    Returns:
        The given timestamp as a datetime object.
    """
    return datetime.strptime(s, DATETIME_FMT)


def week_start(d: date) -> date:
    """This function returns the beginning of the (work) week a given date is in.

    The beginning of a work week is always Monday.

    Args:
        d: the date in format YYYY-MM-DD.

    Returns:
        The Monday of the week the day is in.
    """
    return d - timedelta(days=d.weekday())


def human(dt: datetime) -> str:
    """This function returns a datetime object in human-readable format.

    Format: ddd DD MMM YYYY HH:mm
    Example: Sat 21 Nov 2026 14:20


    Args:
        dt: the datetime object to be converted.

    Returns:
        The date in format ddd DD MMM YYYY HH:mm.
    """
    return dt.strftime("%a %d %b %Y %H:%M")
