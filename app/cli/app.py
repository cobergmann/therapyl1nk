from __future__ import annotations
from pathlib import Path
from app.cli import admin_menu

# TODO import AuthService and Session from services/auth.py
# TODO import Repository from storage/repository.py


def run(data_dir: Path) -> None:
    # TODO read role's menu from ROLE_MENUS
    raise NotImplementedError


def login_screen(auth: AuthService) -> Session:
    raise NotImplementedError


class Services:
    # TODO add attributes that holds all available services
    def __init__(self):
        pass


def build_services(repo: Repository, session: Session) -> Services:
    # TODO create instance of Services that bundles all services for the menus (e.g. s.admin)
    raise NotImplementedError


ROLE_MENUS = {
    "admin": admin_menu.run,
    # TODO import once patient_menu and mhwp_menu have a run function
    # "patient": patient_menu.run,
    # "mhwp": mhwp_menu.run,
}
