"""P1: application startup and demo data reset."""

from __future__ import annotations
import argparse
import os
from pathlib import Path

from app.storage.repository import Repository
from app.storage.seed import create_demo_data
from app.utils.errors import AppError
from app.cli.app import run
from app.services.email import EmailService

# The data folder is next to this file, whichever folder the program is started from.
DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def main() -> None:
    """Handle maintenance commands, initialise demo data and start the CLI."""
    parser = argparse.ArgumentParser(description="TherapyLink")
    parser.add_argument(
        "--reset", action="store_true", help="restore demo data after confirmation"
    )
    parser.add_argument(
        "--test-email",
        metavar="ADDRESS",
        help="send a test email to ADDRESS using the local SMTP configuration",
    )
    args = parser.parse_args()
    if args.reset and args.test_email is not None:
        parser.error("--reset and --test-email cannot be used together")

    try:
        repo = Repository(DATA_FOLDER)
        if args.test_email is not None:
            project_dir = Path(DATA_FOLDER).resolve().parent
            email = EmailService(
                repo,
                project_dir / "config.json",
                project_dir / "outbox",
            )
            status = email.send(
                args.test_email,
                "TherapyLink SMTP test",
                "This is a test email from TherapyLink. No appointment was changed.",
            )
            if status == "sent":
                print("[ok] SMTP accepted the test email for delivery.")
            else:
                print(
                    "[!] SMTP did not send the test email. "
                    "A copy was saved to the local outbox; it was not delivered."
                )
            return
        if args.reset:
            print("This deletes saved data and the audit history, then restores the demo data.")
            answer = input("Continue? [y/N]: ").strip().lower()
            if answer not in ("y", "yes"):
                print("[i] Nothing was changed.")
                return
            repo.delete_all()
            create_demo_data(repo)
            print("[ok] Demo data restored.")
            return
        if len(repo.get_all("users")) == 0:
            create_demo_data(repo)
            print("[i]  First run: demo data created.")
    except AppError as error:
        print("[x] ", error)
        return
    run(repo)


if __name__ == "__main__":
    try:
        main()
    except (
        KeyboardInterrupt,
        EOFError,
    ):  # Ctrl+C: leave quietly; everything is already saved
        print("\nBye.")
