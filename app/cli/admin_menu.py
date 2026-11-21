from __future__ import annotations

from app.cli.prompts import Back, print_menu, ask_int, fail
from app.utils import errors


def run(session: Session, s: Services) -> None:
    # TODO add dictionary with all available admin actions

    while True:
        print_menu("ADMIN MENU", {0: "Log out"})
        # TODO update once options are available
        choice = ask_int("Choose [0]: ", 0, 0)
        if choice == 0:
            return
        try:
            # TODO run selected action
            pass
        except Back:
            continue
        except errors.AppError as e:
            fail(str(e))
