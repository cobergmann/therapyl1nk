from __future__ import annotations
from app.cli import prompts
from app.utils import errors


def run(session: Session, s: Services) -> None:
    # TODO add dictionary with all available admin actions

    while True:
        # TODO print action menu
        # TODO update once options are available
        choice = prompts.ask_int("Enter 0", 0, 0)
        if choice == 0:
            return
        try:
            # TODO run selected action
            pass
        except prompts.Back:
            continue
        except errors.AppError as e:
            prompts.fail(str(e))
