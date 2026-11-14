"""P1: application startup and demo data reset."""

from __future__ import annotations
import argparse
import os

from app.services.auth import AuthService, Session
from app.storage.repository import Repository
from app.storage.seed import create_demo_data
from app.utils.errors import AppError

# The data folder is next to this file, whichever folder the program is started from.
DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def main() -> None:
    """Handle --reset, initialise storage and demo data, then start the CLI."""
    parser = argparse.ArgumentParser(description="TherapyLink")
    parser.add_argument("--reset", action="store_true", help="restore demo data after confirmation")
    args = parser.parse_args()

    try:
        repo = Repository(DATA_FOLDER)
        if args.reset:
            print("This deletes all saved changes and restores the demo data.")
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

    print("=" * 50)
    print("  TherapyLink - Mental Health Support Platform")
    print("=" * 50)
    login_loop(AuthService(repo))


def login_loop(auth: AuthService) -> None:
    """Log in, use the menus, log out, and start again until the user types q."""
    while True:
        username = input("Username [q = quit]: ").strip()
        if username.lower() == "q":
            print("Bye.")
            return
        password = input("Password [Enter = no password]: ")
        try:
            session = auth.login(username, password)
        except AppError as error:
            print("[x] ", error)
            continue
        user = session.user
        print("[ok] Welcome back, " + user.full_name() + " (" + user.role + ").")
        show_menus(session)
        print("[i]  You have been logged out.")


def show_menus(session: Session) -> None:
    """Placeholder until the menus exist."""
    print("[i]  The menus are not written yet.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):   # Ctrl+C: leave quietly; everything is already saved
        print("\nBye.")
