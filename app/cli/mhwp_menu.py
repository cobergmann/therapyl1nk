"""MHWP menu (P5).

This file lists the MHWP options; each option's code lives with its owner:
M-a and M-b in booking_menu.py (P4), M-c and M-d in records_menu.py (P6),
M-e in dashboard_menu.py (P5). Every action has the signature action(session, s).
"""

from app.cli import booking_menu, dashboard_menu, records_menu
from app.cli.prompts import run_menu


def run(session, s) -> None:
    run_menu("MHWP menu", [
        ("My calendar", booking_menu.action_calendar),                       # M-a  P4
        ("Confirm / cancel requests", booking_menu.action_manage_requests),  # M-b  P4
        ("Patient records", records_menu.action_patient_records),            # M-c, M-d  P6
        ("Dashboard", dashboard_menu.action_dashboard),                      # M-e  P5
    ], session, s, main=True)
