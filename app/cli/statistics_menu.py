"""Admin service statistics: user counts, allocations and bookings."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.cli.patient_menu import _menu_loop  # TODO promote to prompts.py
from app.cli.prompts import info, pause
from app.utils.constants import CASELOAD_OVERLOAD_FACTOR
from app.utils.dates import today_str

if TYPE_CHECKING:  # needed to prevent circular imports
    from app.cli.app import Services


# Keys returned by user_statistics(), and how they are labelled on screen.
USER_STATISTIC_LABELS = {
    "patients": "Patients",
    "mhwps": "MHWPs",
    "unallocated": "Unallocated",
    "disabled": "Disabled users",
}

MISSING = "-"  # shown wherever a statistic could not be worked out


def run(s: Services) -> None:
    statistics_menu = {
        1: ("User statistics", user_statistics_action),
        2: ("Allocations", allocation_statistics_action),
        3: ("Bookings", booking_statistics_action),
        0: ("Back", None),
    }

    _menu_loop("SERVICE STATISTICS", statistics_menu, s)


def user_statistics_action(s: Services) -> None:
    """Print the patient, MHWP, unallocated and disabled counts on one line."""
    analytics = _analytics(s)

    if analytics is None:
        return

    statistics = analytics.user_statistics()

    print(f"\nUser statistics (as of {today_str()}):")
    print(
        "   ".join(
            f"{USER_STATISTIC_LABELS.get(key, key)}: {_number(value)}"
            for key, value in statistics.items()
        )
    )
    pause()


def allocation_statistics_action(s: Services) -> None:
    """Print one row per MHWP, busiest first, marking the overloaded ones."""
    analytics = _analytics(s)

    if analytics is None:
        return

    allocations = analytics.allocation_statistics()

    if not allocations:
        info("There are no MHWPs to report on yet.")
        pause()
        return

    rows = []
    overloaded = False
    for mhwp in allocations:
        factor = mhwp.get("overload_factor")
        flagged = _is_overloaded(mhwp)
        overloaded = overloaded or flagged
        rows.append(
            [
                "!" if flagged else "",
                _name(mhwp),
                _number(mhwp.get("patients")),
                _factor(factor),
            ]
        )

    print(f"\nAllocations (as of {today_str()}):")
    _print_table(["", "MHWP", "Patients", "Caseload vs mean"], rows)

    if overloaded:
        print(
            f"! caseload is at least {CASELOAD_OVERLOAD_FACTOR:g} times the mean "
            "across the active MHWPs"
        )

    pause()


def booking_statistics_action(s: Services) -> None:
    """Print confirmed bookings per MHWP for this week and all time."""
    analytics = _analytics(s)

    if analytics is None:
        return

    bookings = analytics.booking_statistics()

    if not bookings:
        info("There are no MHWPs to report on yet.")
        pause()
        return

    rows = []
    for mhwp in bookings:
        rows.append(
            [
                _name(mhwp),
                _number(mhwp.get("confirmed_this_week")),
                _number(mhwp.get("confirmed_all_time")),
                _percent(mhwp.get("confirmed_within_a_day")),
            ]
        )

    print(f"\nConfirmed bookings (as of {today_str()}):")
    _print_table(["MHWP", "This week", "All time", "Within 24h"], rows)
    pause()


def _analytics(s: Services):
    """The analytics service, or None once the user has been told it is missing."""
    analytics = getattr(s, "analytics", None)

    if analytics is None:
        info("Service statistics are unavailable.")
        pause()

    return analytics


def _print_table(headers: list[str], rows: list[list[str]]) -> None:
    """Print a table of text, giving each column the width of its widest cell."""
    widths = [
        max([len(header)] + [len(row[index]) for row in rows])
        for index, header in enumerate(headers)
    ]

    print(_row(headers, widths))

    for row in rows:
        print(_row(row, widths))


def _row(cells: list[str], widths: list[int]) -> str:
    """One table line, columns padded to their width and the right edge trimmed."""
    padded = [cell.ljust(width) for cell, width in zip(cells, widths)]
    return "  ".join(padded).rstrip()


def _name(mhwp: dict) -> str:
    """The MHWP's name, saying so when their account is disabled."""
    name = mhwp.get("name") or "(unnamed)"

    if mhwp.get("disabled"):
        name = name + " (disabled)"

    return name


def _is_overloaded(mhwp: dict) -> bool:
    """True when an active MHWP's caseload is far enough above the mean to flag.

    A disabled MHWP is never flagged: they cannot take on work, so warning that
    they are overloaded would be meaningless. Their caseload is still shown,
    because patients left behind a disabled account need reallocating.
    """
    if mhwp.get("disabled"):
        return False

    factor = mhwp.get("overload_factor")
    return isinstance(factor, (int, float)) and factor >= CASELOAD_OVERLOAD_FACTOR


def _number(value: object) -> str:
    """A count as text, or a dash when there is none."""
    return MISSING if value is None else str(value)


def _factor(value: object) -> str:
    """A ratio to two decimal places, or a dash when there is none."""
    if not isinstance(value, (int, float)):
        return MISSING

    return f"{value:.2f}"


def _percent(value: object) -> str:
    """A ratio from 0 to 1 as a whole percentage, or a dash when there is none."""
    if not isinstance(value, (int, float)):
        return MISSING

    return f"{value * 100:.0f}%"
