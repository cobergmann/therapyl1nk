"""Safety plan menu: patients view and save their own Stanley & Brown safety plan."""

from __future__ import annotations
from typing import TYPE_CHECKING
from app.cli.prompts import Back, ask_int, fail, info, pause, print_menu
from app.utils.constants import SAFETY_PLAN_STEPS
from app.utils.errors import AppError

if TYPE_CHECKING:
    from app.cli.app import Services

def run(s: Services) -> None:
    """Show safety plan until user chooses to go back."""
    while True:
        print_menu("My Safety Plan", {
            1: "View Safety Plan",
            0: "Back"
        })
        try:
            choice = ask_int("Choose [0-1, q to go back]: ", 0, 1)
        except Back:
            return
        if choice == 0:
            return

        try:
            if choice == 1:
                _view_plan(s)
        except Back:
            continue
        except AppError as error:
            fail(str(error))

def _view_plan(s: Services) -> None:
    """Print each step's title and the patient's items under it."""
    plan = s.safety.get_plan()
    if plan is None:
        info("You don't have a safety plan yet.")
        return
    for step in SAFETY_PLAN_STEPS:
        key = step[0]
        title = step[1]
        items = plan.steps.get(key, [])
        print(f"\n{title}:")
        if not items:
            print("  (no items)")
        else:
            number = 1
            for item in items:
                print(f"  {number}. {item}")
                number = number + 1
    pause()