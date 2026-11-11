# TODO add docstrings and implement functions

from datetime import date


class Back(Exception):
    pass


def ask(prompt: str, validator=None, optional: bool = False) -> str | None:
    raise NotImplementedError


def ask_text(prompt: str, optional: bool = False, max_len: int = 200) -> str | None:
    raise NotImplementedError


def ask_email(prompt: str, optional: bool = False) -> str | None:
    raise NotImplementedError


def ask_int(prompt: str, lo: int, hi: int, optional: bool = False) -> int | None:
    raise NotImplementedError


def ask_choice(prompt: str, options: list[str]) -> int:
    # Choices are 0-indexed
    raise NotImplementedError


def ask_multi_choice(prompt: str, options: list[str]) -> list[int]:
    # Choices are 0-indexed
    raise NotImplementedError


def ask_date(prompt: str) -> date:
    raise NotImplementedError


def ask_yes_no(prompt: str, default: bool = False) -> bool:
    raise NotImplementedError


def ask_multiline(prompt: str) -> str:
    raise NotImplementedError


def show_table(headers: list[str], rows: list[list]) -> None:
    raise NotImplementedError


def pause() -> None:
    input("Press Enter to continue")


def print_menu(title: str, options: dict[int, str]) -> None:
    raise NotImplementedError


def ok(msg: str) -> None:
    print(f"[ok] {msg}")


def info(msg: str) -> None:
    print(f"[i] {msg}")


def warn(msg: str) -> None:
    print(f"[!] {msg}")


def fail(msg: str) -> None:
    print(f"[x] {msg}")
