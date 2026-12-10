"""Safety plan menu: patients view and save their own Stanley & Brown safety plan."""

from __future__ import annotations
from typing import TYPE_CHECKING
from app.cli.prompts import (
    Back,
    ask_int,
    fail,
    info,
    pause,
    print_menu,
    ask_multiline,
    ok,
    ask_choice,
)
from app.utils.constants import SAFETY_PLAN_STEPS
from app.utils.errors import AppError

if TYPE_CHECKING:
    from app.cli.app import Services


def run(s: Services) -> None:
    """Show safety plan until user chooses to go back."""
    while True:
        print_menu(
            "My Safety Plan",
            {
                1: "View Safety Plan",
                2: "Edit Safety Plan",
                3: "Remove an item",
                0: "Back",
            },
        )
        try:
            choice = ask_int("Choose [0-3]: ", 0, 3)
        except Back:
            return
        if choice == 0:
            return

        try:
            if choice == 1:
                _view_plan(s)
            elif choice == 2:
                _edit_plan(s)
            elif choice == 3:
                _remove_item(s)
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


def _edit_plan(s: Services) -> None:
    """Ask the patient for items for each step, then save the plan."""
    plan = s.safety.get_plan()
    if plan is None:
        old_steps = {}
    else:
        old_steps = plan.steps

    steps = {}
    for step in SAFETY_PLAN_STEPS:
        key = step[0]
        title = step[1]
        question = step[2]
        old_items = old_steps.get(key, [])

        print(f"\n{title}")
        print(question)
        if old_items:
            print(f"Currently: {', '.join(old_items)}")

        try:
            text = ask_multiline(
                "One item per line. Finish with an empty line.\n"
                "Leave it empty to keep what you have, or type - to clear it."
            )
            if text.strip() == "-":
                items = []
            else:
                items = text.splitlines()
        except Back:
            items = old_items
        steps[key] = items

    s.safety.save_plan(steps)
    ok("Safety plan saved.")


def _remove_item(s: Services) -> None:
    """Ask the patient which step and which item to remove, then save the plan."""
    plan = s.safety.get_plan()
    if plan is None:
        info("You don't have a safety plan yet.")
        return

    titles = []
    for step in SAFETY_PLAN_STEPS:
        titles.append(step[1])
    step_index = ask_choice(
        "Which step to remove an item from? [0 to go back]: ", titles
    )
    key = SAFETY_PLAN_STEPS[step_index][0]
    items = plan.steps.get(key, [])
    if not items:
        info("This step has no items.")
        return
    item_index = ask_choice("Which item do you want to remove? [0 to go back]: ", items)
    removed_item = items.pop(item_index)
    plan.steps[key] = items
    s.safety.save_plan(plan.steps)
    ok(f"Removed: {removed_item}")
