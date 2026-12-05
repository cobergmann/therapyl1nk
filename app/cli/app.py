from __future__ import annotations

from app.cli import admin_menu, mhwp_menu, patient_menu
from app.services.analytics import AnalyticsService
from app.services.mhwp import MHWPService
from app.services.patient import PatientService
from app.services.assessment import AssessmentService
from app.storage.repository import Repository

from app.cli.prompts import (
    Back,
    ask_choice,
    ask_conditions,
    ask_email,
    ask_name,
    ask_text,
    fail,
    info,
    ok,
)

from app.models.user import MHWP, Patient
from app.utils.errors import AppError
from app.services.auth import AuthService, Session
from app.services.admin import AdminService
from app.services.mhwp import MHWPService
from app.services.patient import PatientService
from app.services.safety import SafetyService
from app.services.booking import BookingService
from app.services.resources import DEFAULT_CATALOG_PATH, ResourceService


def run(repo: Repository) -> None:
    print("=" * 50)
    print("  TherapyLink - Mental Health Support Platform")
    print("=" * 50)

    auth = AuthService(repo)

    while True:
        session = login_screen(auth)

        if not session:
            print("Bye.")
            break

        user = session.user
        ok(f"Welcome back, {user.full_name()} ({user.role}).")

        show_menus(session, repo)

        info("You have been logged out.")


def login_screen(auth: AuthService) -> Session | None:
    show_available_accounts(auth.repo)

    while True:
        username = input("Username [r = register, q = quit]: ").strip()

        if username.lower() == "q":
            return None

        if username.lower() == "r":
            register_screen(auth)
            show_available_accounts(auth.repo)
            continue

        password = input("Password (press Enter if none): ")

        try:
            return auth.login(username, password)

        except AppError as error:
            fail(str(error))
            continue


def register_screen(auth: AuthService) -> None:
    """Let a new patient or MHWP create an account."""

    try:
        role = ask_choice("Register as? [1-2, 0 to go back]: ", ["Patient", "MHWP"])

        first_name = ask_name("First name: ")
        last_name = ask_name("Last name: ")
        email = ask_email("Email: ")

        if role == 0:
            emergency_email = ask_email("Emergency contact email: ")

            conditions = ask_conditions(
                "Conditions [Enter to skip, 0 to go back]: ", optional=True
            )

            user = Patient(
                "", first_name, last_name, email, emergency_email, conditions=conditions
            )

        else:
            specialisation = ask_text("Specialisation: ")

            user = MHWP("", first_name, last_name, email, specialisation)

        user.password = input("Password (press Enter for none): ")

        user = auth.register(user)

    except Back:
        return

    except AppError as error:
        fail(str(error))
        return

    ok(f"Account created. Your username is {user.username}.")


class Services:
    """Bundle the services required by role-based menus."""

    def __init__(self):
        self.admin = None
        self.analytics = None
        self.patient = None
        self.mhwp = None
        self.assessment = None
        self.safety = None
        self.booking = None
        self.resources = None


def build_services(repo: Repository, session: Session) -> Services:

    service = Services()

    if session.user.role == "admin":
        service.admin = AdminService(repo, session)

    if session.user.role == "patient":
        service.patient = PatientService(repo, session)
        service.assessment = AssessmentService(repo, session)
        service.safety = SafetyService(repo, session)
        try:
            service.resources = ResourceService(DEFAULT_CATALOG_PATH)
        except AppError:
            # A missing or damaged catalogue must not stop a patient logging in.
            service.resources = None # the menu then shows "unavailable"

    if session.user.role == "mhwp":
        service.mhwp = MHWPService(repo, session)

    if session.user.role in ("admin", "mhwp", "patient"):
        service.analytics = AnalyticsService(repo, session)

    if session.user.role in ("patient", "mhwp"):
        service.booking = BookingService(repo, session)

    return service


def show_menus(session: Session, repo: Repository) -> None:
    """Open the appropriate menu for the current user."""

    user_menu = ROLE_MENUS.get(session.user.role)

    if user_menu is None:
        info("No menu for this role yet.")
        return

    service = build_services(repo, session)

    user_menu(session, service)


def show_available_accounts(repo: Repository) -> None:
    """List usernames that can sign in, without names or patient allocations."""

    try:
        users = repo.get_all("users")
    except AppError:
        return

    groups = (
        ("admin", "Administrator"),
        ("mhwp", "MHWP"),
        ("patient", "Patient"),
    )

    lines = ["Available accounts:", ""]
    found = False

    for role, title in groups:
        usernames = sorted(
            user["username"]
            for user in users
            if user.get("role") == role and isinstance(user.get("username"), str)
        )

        if not usernames:
            continue

        found = True
        lines.append(title)

        for username in usernames:
            lines.append("  " + username)

        lines.append("")

    if found:
        print("\n".join(lines))


ROLE_MENUS = {
    "admin": lambda session, s: admin_menu.run(s),
    "mhwp": lambda session, s: mhwp_menu.run(session, s),
    "patient": lambda session, s: patient_menu.run(s),
}
