"""P1: application startup and demo data reset."""

from __future__ import annotations
import argparse
import os

from app.cli.admin_menu import run as run_admin_menu
from app.cli.mhwp_menu import run as run_mhwp_menu
from app.services.analytics import AnalyticsService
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
        show_login_accounts(auth.repo)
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
        show_menus(session, auth.repo)
        print("[i]  You have been logged out.")


def show_login_accounts(repo: Repository) -> None:
    """Print the saved usernames, grouped by role, before the login prompt."""
    try:
        users = repo.get_all("users")
    except AppError:
        return
    names = {}
    for user in users:
        if type(user.get("id")) == int:
            names[user["id"]] = _person_name(user)
    groups = (
        ("admin", "Administrator"),
        ("mhwp", "MHWP (practitioner, not a patient)"),
        ("patient", "Patient"),
    )
    lines = ["Accounts you can log in with (password is empty, press Enter):", ""]
    found = False
    for role, title in groups:
        members = [user for user in users if user.get("role") == role and type(user.get("username")) == str]
        if not members:
            continue
        found = True
        members.sort(key=lambda user: user["username"])
        lines.append(title)
        for user in members:
            detail = _person_name(user)
            if role == "patient":
                mhwp_id = user.get("mhwp_id")
                mhwp_name = names.get(mhwp_id)
                if mhwp_name:
                    detail = detail + "  —  MHWP: " + mhwp_name
                else:
                    detail = detail + "  —  no MHWP"
            lines.append("  " + user["username"].ljust(12) + detail)
        lines.append("")
    if found:
        print("\n".join(lines))


def _person_name(user: dict) -> str:
    """First and last name from a saved user dictionary."""
    first = user.get("first_name")
    last = user.get("last_name")
    if type(first) != str:
        first = ""
    if type(last) != str:
        last = ""
    return (first + " " + last).strip()


def show_menus(session: Session, repo: Repository) -> None:
    """Open this role's menu. Roles without a menu yet show a placeholder."""
    if session.user.role == "mhwp":
        class Services:
            """P5 services for the MHWP menu. Other services are added with their menus."""

            def __init__(self) -> None:
                self.analytics = AnalyticsService(repo, session)

        run_mhwp_menu(session, Services())
        return
    if session.user.role == "admin":
        class AdminServices:
            """P5 services for the admin summary. P2 adds the other admin services."""

            def __init__(self) -> None:
                self.analytics = AnalyticsService(repo, session)

        run_admin_menu(session, AdminServices())
        return
    print("[i]  The menus are not written yet.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):   # Ctrl+C: leave quietly; everything is already saved
        print("\nBye.")
