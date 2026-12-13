from __future__ import annotations

"""P5: the MHWP menu. Dashboard and charts are wired; the other options are not P5."""

import webbrowser
from typing import TYPE_CHECKING
from datetime import datetime, date, timedelta
from pathlib import Path

from app.cli import prompts
from app.cli.calendar_view import render_week
from app.cli.charts import text_bar_chart, write_html_chart
from app.services.analytics import (
    LOW_STREAK_WEIGHT,
    PHQ9_ITEM9_WEIGHT,
    format_risk_weights,
    format_trend_summary,
    risk_parts,
)
from app.cli import records_menu
from app.services.auth import Session
from app.utils.constants import DATETIME_FMT, MOOD_LEVELS
from app.utils.dates import datetime_from_str, human
from app.utils.errors import AppError

if TYPE_CHECKING:
    from app.cli.app import Services


def run(session: Session, s: Services) -> None:
    """Show the MHWP menu until the user logs out.

    A low-mood alert is printed first, once alerts() has something to say.
    Choosing 0 logs out.
    """
    if session.user.is_disabled:
        prompts.warn("Your account is disabled. You cannot change anything.")

    _show_alerts(session, s)

    prompts.menu_loop(
        "MHWP MENU",
        {
            1: ("My calendar", action_calendar),
            2: ("Manage appointments", action_requests),
            3: ("Patient records", action_records),
            4: ("Dashboard", action_dashboard),
            0: ("Log out", None),
        },
        session,
        s,
    )


def action_calendar(session: Session, s: Services) -> None:
    """M-a. Show the MHWP's weekly calendar."""
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    while True:
        slots = s.booking.week_slots(session.user.id, week_start)

        print(render_week(slots, week_start))
        print("R = Requested | C = Confirmed | P = Past | - = Free")

        _show_weekly_appointments(session, s, week_start)

        try:
            choice = (
                prompts.ask_text("N = Next week, P = Previous week, Q = Back: ")
                .strip()
                .upper()
            )
        except prompts.Back:
            return

        if choice == "N":
            week_start += timedelta(days=7)
        elif choice == "P":
            week_start -= timedelta(days=7)
        elif choice == "Q":
            return
        else:
            prompts.warn("Please choose N, P or Q.")


def _show_weekly_appointments(session: Session, s: Services, week_start: date) -> None:
    """Display patient details for appointments in the selected week."""

    week_end = week_start + timedelta(days=7)

    appointments = s.booking.for_mhwp(
        session.user.id,
        statuses=["REQUESTED", "CONFIRMED"],
    )

    appointments = [
        appointment
        for appointment in appointments
        if week_start <= datetime_from_str(appointment.start).date() < week_end
    ]

    appointments.sort(key=lambda appointment: datetime_from_str(appointment.start))

    print("\nWEEKLY APPOINTMENTS")

    if not appointments:
        prompts.info("No appointments scheduled for this week.")
        print()
        return

    rows = []

    for appointment in appointments:
        start = datetime_from_str(appointment.start)

        patient = s.booking.repo.get("users", appointment.patient_id)

        if patient is not None:
            name = f"{patient['first_name']} " f"{patient['last_name']}"
        else:
            name = "Unknown patient"

        rows.append(
            [
                start.strftime("%d/%m/%Y"),
                start.strftime("%H:%M"),
                appointment.patient_id,
                name,
                appointment.status,
            ]
        )

    prompts.show_table(
        ["Date", "Time", "Patient ID", "Patient", "Status"],
        rows,
    )

    print()


def action_requests(session: Session, s: Services) -> None:
    """M-b. Manage upcoming appointments."""
    prompts.menu_loop(
        "MANAGE APPOINTMENTS",
        {
            1: (
                "Confirm pending appointment",
                lambda: _manage_appointment(session, s, "confirm"),
            ),
            2: (
                "Cancel appointment",
                lambda: _manage_appointment(session, s, "cancel"),
            ),
            0: ("Back", None),
        },
    )


def _manage_appointment(session: Session, s: Services, action: str) -> None:
    """Select and manage an eligible future appointment."""

    now = datetime.now()

    if action == "confirm":
        appointments = s.booking.pending_for_mhwp(session.user.id)
        statuses = ("REQUESTED",)
        title = "PENDING APPOINTMENT REQUESTS"

    else:
        appointments = s.booking.for_mhwp(session.user.id)
        statuses = ("REQUESTED", "CONFIRMED")
        title = "UPCOMING ACTIVE APPOINTMENTS"

    appointments = [
        a
        for a in appointments
        if a.status in statuses and datetime_from_str(a.start) > now
    ]

    appointments.sort(key=lambda a: datetime_from_str(a.start))

    if not appointments:
        prompts.info("No eligible upcoming appointments.")
        return

    print(f"\n{title}")

    _show_appointment_table(appointments)

    choice = prompts.ask_int(
        f"Select appointment [1-{len(appointments)}, " "0 to go back]: ",
        1,
        len(appointments),
    )

    appointment = appointments[choice - 1]

    if action == "confirm":
        result = s.booking.confirm(appointment.id)

        prompts.ok(
            f"Appointment #{result.id} confirmed for "
            f"{human(datetime_from_str(result.start))}."
        )

    elif action == "cancel":
        if prompts.ask_yes_no("Cancel this appointment? [y/N]: "):
            result = s.booking.cancel(appointment.id)

            prompts.ok(f"Appointment #{result.id} cancelled.")
        else:
            prompts.info("No changes were made to the appointment.")


def _show_appointment_table(appointments) -> None:
    """Display appointments in a numbered table."""

    rows = []

    for i, appointment in enumerate(appointments, start=1):
        start = datetime_from_str(appointment.start)

        rows.append(
            [
                i,
                appointment.patient_id,
                start.strftime("%d/%m/%Y"),
                start.strftime("%H:%M"),
                appointment.status,
            ]
        )

    prompts.show_table(
        ["No.", "Patient ID", "Date", "Time", "Status"],
        rows,
    )


def action_records(session: Session, s: Services) -> None:
    """M-c / M-d. Open a patient record."""
    service = getattr(s, "mhwp", None)
    if service is None:
        prompts.info("Patient records are unavailable.")
        return
    records_menu.run(service)


def action_dashboard(session: Session, s: Services) -> None:
    """M-e. Summary table, then the terminal chart and the HTML chart."""
    analytics = getattr(s, "analytics", None)
    if analytics is None or session.user.id is None:
        prompts.info("coming soon")
        return
    rows = analytics.dashboard(session.user.id)
    _print_dashboard(rows)
    if not rows:
        return
    try:
        choice = _ask_in_range(
            f"View chart for which patient? [1-{len(rows)}, 0 to go back]: ",
            1,
            len(rows),
        )
    except prompts.Back:
        return
    row = rows[choice - 1]
    patient = analytics.get_patient(row["patient_id"])
    moods = analytics.patient_moods(row["patient_id"])
    print()
    print(row["name"] + " - mood, last 14 days")
    print(text_bar_chart(moods, 14))
    print(format_trend_summary(row))
    path = write_html_chart(patient, moods, analytics.chart_dir())
    try:
        webbrowser.open(path.resolve().as_uri())
    except OSError:
        prompts.info("The chart file is saved. The browser could not be opened.")
    prompts.ok(f"Chart saved to {_display_path(path)} - opening in your browser.")
    prompts.pause()


def _show_alerts(session: Session, s: Services) -> None:
    """Print low-mood alerts for this MHWP. An empty list prints nothing."""
    analytics = getattr(s, "analytics", None)
    if analytics is None or session.user.id is None:
        return
    try:
        for message in analytics.alerts(session.user.id):
            prompts.warn(message)
        for note in analytics.email_alerts(session.user.id):
            prompts.info(note)
    except AppError as e:
        prompts.fail(str(e))


def _print_dashboard(rows: list[dict]) -> None:
    """Print patients highest risk score first, with the points that set that order."""
    noun = "patient" if len(rows) == 1 else "patients"
    print(f"DASHBOARD  ({len(rows)} {noun})")
    print(format_risk_weights())
    print()
    print("Ranked order:")
    for index, row in enumerate(rows, start=1):
        parts = risk_parts(
            row["low_streak"],
            row["trend"],
            row["phq9_item9"],
        )
        item9 = "none" if row["phq9_item9"] is None else str(row["phq9_item9"])
        counted = parts["streak_days"]
        actual = row["low_streak"]
        if actual == counted:
            streak_line = (
                f"   mood streak {actual} x {LOW_STREAK_WEIGHT} "
                f"= {parts['streak_points']}"
            )
        else:
            streak_line = (
                f"   mood streak {actual} days, {counted} counted x {LOW_STREAK_WEIGHT} "
                f"= {parts['streak_points']}"
            )
        print(f"{index}. {row['name']} - risk {row['risk_score']}")
        print(streak_line)
        print(f"   mood trend {parts['trend']} = {parts['trend_points']}")
        print(
            f"   PHQ-9 item 9 {item9} x {PHQ9_ITEM9_WEIGHT} = {parts['item9_points']}"
        )
        print(
            f"   {parts['streak_points']} + {parts['trend_points']} + "
            f"{parts['item9_points']} = {row['risk_score']}"
        )
        print(
            f"   last mood {_mood_label(row['last_mood'])}, "
            f"7-day average {_avg_label(row['avg7'])}, "
            f"next appointment {_appointment_label(row['next_appointment'])}"
        )
        print()
    print("Mood trend")
    for row in rows:
        print(" " + row["name"])
        for line in format_trend_summary(row).splitlines():
            print("  " + line)
    print()


def _mood_label(mood) -> str:
    if mood is None:
        return "-"
    label, _colour = MOOD_LEVELS.get(mood.level, (str(mood.level), ""))
    return f"{label} ({mood.level})"


def _avg_label(value) -> str:
    if value is None:
        return "-"
    return f"{value:.1f}"


def _appointment_label(appointment) -> str:
    if not appointment:
        return "-"
    start = _parse_start(appointment.get("start"))
    if start is None:
        return "-"
    return start.strftime("%a %d %b %H:%M")


def _parse_start(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value, DATETIME_FMT)
    except ValueError:
        return None


def _display_path(path: Path) -> Path:
    """Prefer a path relative to the folder the program was started from."""
    try:
        return path.resolve().relative_to(Path.cwd())
    except ValueError:
        return path


def _ask_in_range(prompt: str, lo: int, hi: int) -> int:
    """Read a whole number in range. Uses prompts.ask_int once that function exists."""
    try:
        return prompts.ask_int(prompt, lo, hi)
    except NotImplementedError:
        pass
    while True:
        raw = input(prompt + ": ").strip()
        if raw == "0" and not (lo <= 0 <= hi):
            raise prompts.Back
        if raw.isdigit() and lo <= int(raw) <= hi:
            return int(raw)
        prompts.fail(f"Please enter a whole number between {lo} and {hi}.")
