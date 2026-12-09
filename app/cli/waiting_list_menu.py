"""Patient menu for joining or leaving the waiting list."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.cli.prompts import ok

if TYPE_CHECKING:
    from app.cli.app import Services


def run(s: Services) -> None:
    from app.cli.patient_menu import _menu_loop

    _menu_loop(
        "WAITING LIST",
        {
            1: ("Join the waiting list", join_action),
            2: ("Leave the waiting list", leave_action),
            0: ("Back", None),
        },
        s,
    )


def join_action(s: Services) -> None:
    s.booking.join_waiting_list()
    ok("You joined your MHWP's waiting list.")


def leave_action(s: Services) -> None:
    s.booking.leave_waiting_list()
    ok("You left the waiting list.")
