"""Application loop: login screen -> role menu -> log out -> login screen.

Skeleton version written by the skeleton owner; P2 owns this file from here on.
"""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.cli import admin_menu, mhwp_menu, patient_menu
from app.cli.prompts import LogOut, fail, info, ok, warn
from app.services.admin import AdminService
from app.services.analytics import AnalyticsService
from app.services.auth import AuthService, Session
from app.services.booking import BookingService
from app.services.email import EmailService
from app.services.mhwp import MHWPService
from app.services.patient import PatientService
from app.services.resources import ResourceService
from app.services.users import UserService
from app.utils.constants import CONFIG_FILE, MEDITATIONS_FILE, OUTBOX_DIR_NAME, Role
from app.utils.errors import AuthError, DataFileError

log = logging.getLogger(__name__)

ROLE_TITLES = {Role.ADMIN: "administrator", Role.MHWP: "MHWP", Role.PATIENT: "patient"}
ROLE_MENUS = {Role.ADMIN: admin_menu.run, Role.MHWP: mhwp_menu.run, Role.PATIENT: patient_menu.run}


@dataclass
class Services:
    """Every service, created once after login and handed to the menus as `s`."""
    auth: AuthService
    users: UserService
    admin: AdminService
    patient: PatientService
    resources: ResourceService
    email: EmailService
    booking: BookingService
    mhwp: MHWPService
    analytics: AnalyticsService
    data_dir: Path   # e.g. charts go to s.data_dir / EXPORTS_DIR_NAME


def build_services(repo, session: Session, data_dir: Path) -> Services:
    """After login, create every service once and bundle them for the menus."""
    data_dir = Path(data_dir)
    email = EmailService(repo, CONFIG_FILE, data_dir / OUTBOX_DIR_NAME)
    return Services(
        auth=AuthService(repo),
        users=UserService(repo, session),
        admin=AdminService(repo, session),
        patient=PatientService(repo, session),
        resources=ResourceService(MEDITATIONS_FILE),
        email=email,
        booking=BookingService(repo, session, email),
        mhwp=MHWPService(repo, session),
        analytics=AnalyticsService(repo, session),
        data_dir=data_dir,
    )


def run(repo, data_dir: Path) -> None:
    """Main loop. Ctrl+C or the end of the input says Bye and exits cleanly; a
    damaged data file stops with a message saying how to fix it; any other
    unexpected error is logged, one line is shown, and we go back to login."""
    auth = AuthService(repo)
    print_banner()
    while True:
        try:
            session = login_screen(auth)
            if session is None:
                print("Bye.")
                return
            start_session(repo, session, data_dir)
        except (KeyboardInterrupt, EOFError):
            print("\nBye.")
            return
        except DataFileError as error:
            fail(str(error))
            return
        except Exception:
            log.exception("Unexpected error")
            fail("Something went wrong. The details were written to data/logs/app.log.")


def print_banner() -> None:
    line = "=" * 50
    print(line)
    print("  TherapyLink - Mental Health Support Platform")
    print(line)


def login_screen(auth: AuthService) -> Optional[Session]:
    """Ask for a username and password until they match. None if the user types q."""
    print()
    while True:
        username = input("Username [q = quit]: ").strip()
        if username.lower() == "q":
            return None
        if not username:
            continue
        password = input("Password [Enter = no password]: ")
        try:
            return auth.login(username, password)
        except AuthError as error:
            fail(str(error))


def start_session(repo, session: Session, data_dir: Path) -> None:
    """Welcome the user and run their role's menu until they type q (LogOut),
    from the menu or from any question inside it; then log out."""
    user = session.user
    ok(f"Welcome back, {user.full_name} ({ROLE_TITLES.get(user.role, user.role)}).")
    if user.is_disabled:
        warn("Your account has been disabled by the administrator.")
        print("     You can view your data but cannot change anything.")
    services = build_services(repo, session, data_dir)
    try:
        ROLE_MENUS[user.role](session, services)
    except LogOut:
        pass
    services.auth.logout(session)
    info("You have been logged out.")
