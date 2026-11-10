"""Text week view for booking (P4). render_week is pure, so it can be tested
without a terminal."""

from datetime import date
from typing import List

from app.services.booking import Slot


def render_week(slots: List[Slot], week_start: date) -> str:
    """Draw the week as plain ASCII (see "Booking in the text week view" in the
    group plan): days across (Mon-Fri, e.g. "Mon 09"), 09:00-16:00 down,
    [    ] free, [ R  ] requested, [ C  ] confirmed, a * on the user's own,
    [ -- ] past, and a legend line. Returns the text; prints nothing."""
    raise NotImplementedError("P4: render_week (M-a, P-e)")


def pick_slot(slots: List[Slot], week_start: date):
    """Read a slot such as "Thu 14:00" (case does not matter). Prompt, built with
    prompts.ask(..., answers="e.g. Thu 14:00, n = next week, p = previous week"):
    "Pick a slot [e.g. Thu 14:00, n = next week, p = previous week, b = back, q = log out]: "
    Returns the slot's start datetime if it is FREE; "next" for n and "prev" for p
    (the caller changes week); b raises Back and q raises LogOut, as everywhere;
    anything else -> [!] and ask again."""
    raise NotImplementedError("P4: pick_slot (P-e)")
