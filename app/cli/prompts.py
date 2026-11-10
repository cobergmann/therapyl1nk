"""Shared input and output helpers. Every input() in the program goes through here.

Skeleton version: the core works (ask, ask_text, ask_email, ask_int, ask_choice,
ask_yes_no, pause, run_menu and the message helpers). P2 owns this file and
writes the stubs at the bottom (ask_date, ask_multi_choice, ask_multiline,
show_table).

Keys - the same everywhere (README "Keys"):
  - menu options are numbers from 1
  - b = back: leave this question or screen and go back one step (raises Back)
  - q = log out: straight back to the login screen (raises LogOut);
    at the login screen itself, q quits the program

Prompt format - the same for every question:

    <question> [<what you can type>]:

The square brackets list everything that can be typed, in this order: the
answers, what Enter does, then "b = back, q = log out". Any other information
goes in round brackets before them. ask() builds the square brackets, so use
the ask_* functions and run_menu() instead of calling input() yourself.

    Choose [1-5, q = log out]:                                      main menu
    Choose [1-2, b = back, q = log out]:                            sub-menu
    Edit which user? [1-11, b = back, q = log out]:                 ask_choice
    Delete this user? [y/n, Enter = no, b = back, q = log out]:     ask_yes_no
    First name (now: Alice) [Enter = keep, b = back, q = log out]:  optional
    Name [b = back, q = log out]:                                   required text

Messages start with [ok] [i] [!] [x]. Plain ASCII only (no box-drawing
characters or colour codes).
"""

import logging
from typing import Callable, List, Optional, Sequence, Tuple

from app.utils.errors import AppError, ValidationError
from app.utils.validators import validate_email

log = logging.getLogger(__name__)


class Back(Exception):
    """The user typed b. The menu that is showing catches it and is shown again
    (or, if it is a sub-menu, it closes and the menu above it is shown)."""


class LogOut(Exception):
    """The user typed q. It passes through every menu up to app.start_session(),
    which logs the user out."""


# ----------------------------------------------------------------------
# Messages
# ----------------------------------------------------------------------
def ok(message: str) -> None:
    """The action worked."""
    print(f"[ok] {message}")


def info(message: str) -> None:
    """Information."""
    print(f"[i]  {message}")


def warn(message: str) -> None:
    """Something is wrong with the input; the question is asked again."""
    print(f"[!]  {message}")


def fail(message: str) -> None:
    """The action was refused (disabled account, no permission, wrong state)."""
    print(f"[x]  {message}")


def print_header(title: str) -> None:
    print()
    print(title.upper())


# ----------------------------------------------------------------------
# Questions
# ----------------------------------------------------------------------
def keys_hint(answers: str = "", enter: str = "", back: bool = True) -> str:
    """The square-bracket part of a prompt, e.g. "[1-5, Enter = skip, b = back, q = log out]".
    answers: what can be typed ("1-5", "y/n", "c = confirm, x = cancel"); enter: what
    Enter does ("skip", "keep", ...); back=False leaves out "b = back" (main menus)."""
    parts = [answers] if answers else []
    if enter:
        parts.append(f"Enter = {enter}")
    if back:
        parts.append("b = back")
    parts.append("q = log out")
    return "[" + ", ".join(parts) + "]"


def ask(prompt: str, validator: Optional[Callable] = None, optional: bool = False,
        answers: str = "", enter: str = "skip", back: bool = True):
    """The core: show "<prompt> [<keys_hint>]: " and read one line (spaces removed).
      "b"                  -> raise Back
      "q"                  -> raise LogOut
      optional and empty   -> return None ("Enter = <enter>" is shown in the brackets)
      required and empty   -> [!] and ask again
      with a validator     -> return validator(text); on ValidationError print
                              its message with [!] and ask again
    Every other ask_* function is built on this."""
    shown = f"{prompt} {keys_hint(answers, enter if optional else '', back)}: "
    while True:
        text = input(shown).strip()
        _check_keys(text)
        if text == "":
            if optional:
                return None
            warn("This answer is required.")
            continue
        if validator is None:
            return text
        try:
            return validator(text)
        except ValidationError as error:
            warn(str(error))


def ask_text(prompt: str, optional: bool = False, max_len: int = 200,
             enter: str = "skip") -> Optional[str]:
    """Free text of at most max_len characters."""
    def check(text: str) -> str:
        if len(text) > max_len:
            raise ValidationError(f"Please keep it to {max_len} characters or fewer.")
        return text
    return ask(prompt, check, optional, enter=enter)


def ask_email(prompt: str, optional: bool = False, enter: str = "skip") -> Optional[str]:
    """An email address, checked and lower-cased by validators.validate_email."""
    return ask(prompt, validate_email, optional, enter=enter)


def ask_int(prompt: str, lo: int, hi: int, optional: bool = False,
            back: bool = True) -> Optional[int]:
    """A whole number from lo to hi; the brackets show "lo-hi"."""
    def check(text: str) -> int:
        number = _whole_number(text)
        if number is None or not lo <= number <= hi:
            raise ValidationError(f"Please type a number from {lo} to {hi}.")
        return number
    return ask(prompt, check, optional, answers=f"{lo}-{hi}", back=back)


def ask_choice(prompt: str, options: Sequence[str]) -> int:
    """Print the options as a numbered list (from 1) and return the chosen INDEX (from 0)."""
    _print_numbered(options)
    return ask_int(prompt, 1, len(options)) - 1


def ask_yes_no(prompt: str, default: bool = False) -> bool:
    """Shows [y/n, Enter = no, ...] (or Enter = yes when default is True).
    Upper or lower case both work: y, Y, yes, YES, n, No ..."""
    shown = f"{prompt} {keys_hint('y/n', 'yes' if default else 'no')}: "
    while True:
        text = input(shown).strip().lower()
        _check_keys(text)
        if text == "":
            return default
        if text in ("y", "yes"):
            return True
        if text in ("n", "no"):
            return False
        warn("Please type y or n.")


def pause() -> None:
    """Wait until the user has read the screen."""
    input("Continue [Enter]: ")


# ----------------------------------------------------------------------
# Menus
# ----------------------------------------------------------------------
MenuEntry = Tuple[str, Callable]


def run_menu(title: str, entries: Sequence[MenuEntry], session, services,
             main: bool = False) -> None:
    """Show a numbered menu (options from 1) and run the option picked.

    The prompt follows the same format as every other question:
      main menu  (main=True: admin_menu, patient_menu, mhwp_menu)  Choose [1-5, q = log out]
      sub-menu   (main=False)                Choose [1-2, b = back, q = log out]
    b closes a sub-menu (at a main menu it only says how to log out).
    q raises LogOut from any menu; app.start_session() catches it.

    entries are (label, action) pairs; picking a number calls action(session, services).
    Nothing an action raises ends the program:
      Back                 -> this menu is shown again
      LogOut               -> passed on (log out)
      AppError             -> its message with [x]
      NotImplementedError  -> "Coming soon" (an option whose code is not written yet)
      anything else        -> written to data/logs/app.log, one friendly line shown
    Ctrl+C and the end of the input are passed on, so app.run() can say Bye.
    """
    count = len(entries)
    while True:
        print_header(title)
        _print_numbered([label for label, _ in entries])
        try:
            choice = ask_int("Choose", 1, count, back=not main)
        except Back:
            if main:
                warn("This is the main menu. Type q to log out.")
                continue
            return
        label, action = entries[choice - 1]
        try:
            action(session, services)
        except Back:
            continue
        except LogOut:
            raise
        except NotImplementedError as error:
            detail = f" ({error})" if str(error) else ""
            info(f"Coming soon - this option is not implemented yet{detail}.")
        except AppError as error:
            fail(str(error))
        except (KeyboardInterrupt, EOFError):   # EOFError is an Exception: let it through first
            raise
        except Exception:
            log.exception("Unexpected error in menu option %r", label)
            fail("Something went wrong. The details were written to data/logs/app.log.")


def _print_numbered(options: Sequence[str]) -> None:
    """Menus and ask_choice() print their options the same way."""
    for number, option in enumerate(options, start=1):
        print(f"  {number:>2} {option}")


def _whole_number(text: str) -> Optional[int]:
    try:
        return int(text)
    except ValueError:
        return None


def _check_keys(text: str) -> None:
    """b and q mean the same at every prompt."""
    if text.lower() == "b":
        raise Back()
    if text.lower() == "q":
        raise LogOut()


# ----------------------------------------------------------------------
# P2: to be written (see the skipped tests in tests/test_prompts.py).
# Build them on ask() so they follow the prompt format above.
# ----------------------------------------------------------------------
def ask_date(prompt: str, optional: bool = False):
    """A real date, returned as a date (dates.parse_date). Prompt:
    "<prompt> [YYYY-MM-DD, b = back, q = log out]: ".
    "2026-02-30" -> [!] "2026-02-30 is not a real date." and ask again."""
    raise NotImplementedError("P2: ask_date")


def ask_multi_choice(prompt: str, options: Sequence[str], current: Sequence[int] = ()) -> List[int]:
    """Print the options numbered from 1 (several per line is fine) and read numbers
    such as "1, 8". Prompt: "<prompt> [e.g. 1, 8, Enter = keep, b = back, q = log out]: ".
    Returns INDICES from 0 - the menu maps them to values. Enter keeps `current`.
    Anything out of range -> [!] and ask again."""
    raise NotImplementedError("P2: ask_multi_choice")


def ask_multiline(prompt: str) -> str:
    """For the journal. First line: "<prompt> [empty line = finish, b = back, q = log out]",
    then read lines shown with "> " until an empty line. Returns the lines joined with
    "\\n", or "" if nothing was written. b or q on the FIRST line work as everywhere
    else; after that they are text."""
    raise NotImplementedError("P2: ask_multiline")


def show_table(headers: Sequence[str], rows: Sequence[Sequence]) -> None:
    """Print rows under the headers in aligned columns, plain ASCII. None shows as "-"."""
    raise NotImplementedError("P2: show_table")
