"""P2: prompts to collect input from the user via the CLI."""

from datetime import date
from typing import Any

from app.storage.repository import Repository
from app.utils.errors import AlreadyExists, AppError, ValidationError
from app.utils.validators import (
    validate_name,
    validate_email,
    validate_text,
    validate_int,
    validate_date,
)
from app.utils.constants import CONDITIONS, MAX_LEN_SPECIALISATION


class Back(Exception):
    """This exception is handled in the menu loop to show the menu again."""


def ask(prompt: str, validator=None, optional: bool = False, *, back: str | None = "0") -> Any:
    while True:
        raw = input(prompt).strip()
        if not raw:
            if optional:
                return None
            warn("Input required.")
            continue
        if back is not None and raw.lower() == back.lower():  # prompt says "0 to go back"
            raise Back
        if validator is None:
            return raw
        try:
            return validator(raw)
        except ValidationError as error:
            warn(str(error))


def ask_name(prompt: str, optional: bool = False) -> str | None:
    return ask(prompt, validate_name, optional)


def ask_text(prompt: str, optional: bool = False, max_len: int = 200) -> str | None:
    return ask(prompt, lambda v: validate_text(v, max_len), optional)


def ask_email(
    prompt: str,
    optional: bool = False,
    *,
    repo: Repository | None = None,
    user_id: int | None = None,
) -> str | None:
    def validate(value: str) -> str:
        email = validate_email(value)
        if repo is not None:
            try:
                repo.require_available_email(email, user_id=user_id)
            except AlreadyExists as error:
                raise ValidationError(str(error)) from error
        return email

    return ask(prompt, validate, optional)


def ask_conditions(
    prompt: str,
    optional: bool = False,
    *,
    allow_clear: bool = True,
) -> list[str] | None:
    options = CONDITIONS + ["(none)"] if allow_clear else CONDITIONS
    _print_options(options)
    return ask(prompt, lambda raw: _conditions_from_raw(raw, options), optional)


def _conditions_from_raw(raw: str, options: list[str]) -> list[str]:
    indices = _parse_choices(raw, len(options))
    if len(options) - 1 in indices:  # this represents the (none) condition which clears
        if len(indices) > 1:
            raise ValidationError("Select conditions, or (none), but not both.")
        else:
            return []
    return [options[i] for i in indices]


def ask_specialisation(prompt: str, optional: bool = False) -> str | None:
    return ask(prompt, lambda v: validate_text(v, MAX_LEN_SPECIALISATION), optional)


def ask_int(prompt: str, lo: int, hi: int, optional: bool = False) -> int | None:
    # 0 is a real answer on menus whose range includes it. Elsewhere it goes back.
    if lo <= 0 <= hi:
        return ask(prompt, lambda v: validate_int(v, lo, hi), optional, back=None)
    return ask(prompt, lambda v: validate_int(v, lo, hi), optional)


def ask_choice(prompt: str, options: list[str]) -> int:
    _print_options(options)

    return (
        ask_int(prompt, 1, len(options)) - 1
    )  # display starts at 1 but code reads from 0


def ask_multi_choice(prompt: str, options: list[str]) -> list[int]:
    _print_options(options)

    return ask(prompt, lambda raw: _parse_choices(raw, len(options)))


def _print_options(options):
    if not options:
        info("Nothing to choose from.")
        raise Back

    for i, option in enumerate(options, start=1):
        print(f"    {i} {option}")


def _parse_choices(raw: str, count: int) -> list[int]:
    chosen = []
    for part in raw.replace(",", " ").split():
        index = (
            validate_int(part, 1, count) - 1
        )  # display starts at 1 but code reads from 0
        if index not in chosen:
            chosen.append(index)
    if not chosen:  # user might give us an empty choice (e.g. ",,,")
        raise ValidationError("Please select at least one option.")
    return sorted(chosen)


def ask_date(prompt: str, optional: bool = False) -> date:
    return ask(prompt, validate_date, optional)


def ask_yes_no(prompt: str, default: bool = False) -> bool:
    while True:
        raw = input(prompt).strip().lower()
        if not raw:
            return default
        if raw == "0":  # prompt says "0 to go back"
            raise Back
        if raw not in ["y", "n", "yes", "no"]:
            warn("Please enter y or N.")
            continue
        return raw in ["y", "yes"]


def ask_multiline(prompt: str) -> str:
    print(prompt)
    lines = []
    while True:
        line = input("> ").strip()
        if not line:  # prompt says "Finish with an empty line"
            break
        lines.append(line)
    if not lines:  # prompt says "Leave it empty to cancel"
        raise Back
    return "\n".join(lines)


def show_table(headers: list[str], rows: list[list]) -> None:
    if not rows:
        info("Nothing to show.")
        return
    # Disclaimer: this code snippet has been generated by AI
    text_rows = [[("" if cell is None else str(cell)) for cell in row] for row in rows]
    widths = [max(len(cell) for cell in col) for col in zip(headers, *text_rows)]
    print("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("  ".join("-" * w for w in widths))
    for row in text_rows:
        print("  ".join(cell.ljust(w) for cell, w in zip(row, widths)))


def pause() -> None:
    input("Press Enter to continue")


def print_menu(title: str, options: dict[int, str]) -> None:
    print(title)
    for i, option in options.items():
        print(f"    {i} {option}")

def menu_loop(title: str, actions: dict, *args, before=None) -> None:
    """Show a numbered menu repeatedly until user picks 0/presses Back."""
    low, high = min(actions), max(actions)
    while True:
        if before is not None:
            try:
                before()
            except AppError as error:
                fail(str(error))
                return
        print_menu(title, {number: label for number, (label,_handler) in actions.items()})
        try:
            choice = ask_int(f"Choose [{low}-{high}]: ", low, high)
        except Back:
            return
        if choice == 0:
            return
        try:
            actions[choice][1](*args)
        except Back:
            continue
        except AppError as error:
            fail(str(error))

def ok(msg: str) -> None:
    print(f"[ok] {msg}")


def info(msg: str) -> None:
    print(f"[i] {msg}")


def warn(msg: str) -> None:
    print(f"[!] {msg}")


def fail(msg: str) -> None:
    print(f"[x] {msg}")
