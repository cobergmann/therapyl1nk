from __future__ import annotations
from pathlib import Path
from app.cli import admin_menu, mhwp_menu
from app.services.analytics import AnalyticsService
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
        user_menu = ROLE_MENUS.get(user.role)
        if user_menu:
            service = build_services(repo, session)
            user_menu(service)
        else:
            info("No menu for this role yet.")
        info("You have been logged out.")


def login_screen(auth: AuthService) -> Session | None:
    while True:
        username = input("Username [r = register, q = quit]: ")
        if username.lower() == "q":
            return
        if username.lower() == "r":
            register_screen(auth)
            continue
        password = input("Password (press Enter if none): ")
        try:
            return auth.login(username, password)
        except AppError as error:
            fail(str(error))
            continue


def register_screen(auth: AuthService) -> None:
    """Let a new patient or MHWP create an account, then go back to the login prompt."""
    try:
        role = ask_choice("Register as? [1-2, q to go back]: ", ["Patient", "MHWP"])
        first_name = ask_name("First name: ")
        last_name = ask_name("Last name: ")
        email = ask_email("Email: ")
        if role == 0:
            emergency_email = ask_email("Emergency contact email: ")
            conditions = ask_conditions(
                "Conditions [Enter to skip, q to go back]: ", optional=True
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
    def __init__(self):
        self.admin = None


def build_services(repo: Repository, session: Session) -> Services:
    # TODO create instance of Services that bundles all services for the menus (e.g. s.admin)
    service = Services()
    if session.user.role == "admin":
        service.admin = AdminService(repo, session)

    return service


ROLE_MENUS = {
    "admin": admin_menu.run,
    "mhwp": mhwp_menu.run,
    # TODO import once patient_menu has a run function
    # "patient": patient_menu.run,
}
