"""P5: the MHWP menu. Dashboard and charts are wired; the other options are not P5."""

from __future__ import annotations

import webbrowser
from datetime import datetime
from pathlib import Path

from app.cli import prompts
from app.cli.charts import text_bar_chart, write_html_chart
from app.services.analytics import format_risk_weights, format_trend_summary
from app.cli import records_menu
from app.services.auth import Session
from app.utils import errors
from app.utils.constants import DATETIME_FMT, MOOD_LEVELS


def run(session: Session, s: Services) -> None:
    """Show the MHWP menu until the user logs out.

    A low-mood alert is printed first, once alerts() has something to say.
    Choosing 0, or q, logs out.
    """
    _show_alerts(session, s)
    actions = {
        1: action_calendar,
        2: action_requests,
        3: action_records,
        4: action_dashboard,
    }
    while True:
        _print_menu()
        try:
            choice = _ask_in_range("Choose [0-4]", 0, 4)
        except prompts.Back:
            return
        if choice == 0:
            return
        try:
            actions[choice](session, s)
        except prompts.Back:
            continue
        except errors.AppError as error:
            prompts.fail(str(error))


def action_calendar(session: Session, s: Services) -> None:
    """M-a. Week view of requested and confirmed appointments."""
    prompts.info("coming soon")


def action_requests(session: Session, s: Services) -> None:
    """M-b. Confirm or cancel a patient's request."""
    prompts.info("coming soon")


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
            f"View chart for which patient? [1-{len(rows)}, q to go back]",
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


def _show_alerts(session: Session, s: Services) -> None:
    """Print low-mood alerts for this MHWP. An empty list prints nothing."""
    analytics = getattr(s, "analytics", None)
    if analytics is None or session.user.id is None:
        return
    for message in analytics.alerts(session.user.id):
        prompts.warn(message)
    for note in analytics.email_alerts(session.user.id):
        prompts.info(note)


def _print_menu() -> None:
    print("MHWP MENU")
    print(" 1  My calendar")
    print(" 2  Confirm / cancel requests")
    print(" 3  Patient records")
    print(" 4  Dashboard")
    print(" 0  Log out")


def _print_dashboard(rows: list[dict]) -> None:
    """Print the MHWP summary table, highest risk score first."""
    noun = "patient" if len(rows) == 1 else "patients"
    print(f"DASHBOARD  ({len(rows)} {noun})")
    print(format_risk_weights())
    print()
    print(
        f" {'#':<3} {'Patient':<18} {'Score':<7} {'Last mood':<14} "
        f"{'7-day avg':<11} {'Low streak':<12} {'Item 9':<8} {'Missed':<8} Next appointment"
    )
    for index, row in enumerate(rows, start=1):
        print(
            f" {index:<3} {_clip(row['name'], 18):<18} {row['risk_score']:<7} "
            f"{_mood_label(row['last_mood']):<14} {_avg_label(row['avg7']):<11} "
            f"{_streak_label(row):<12} {_item9_label(row):<8} "
            f"{row['missed_appointments']:<8} {_appointment_label(row['next_appointment'])}"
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


def _item9_label(row: dict) -> str:
    item = row.get("phq9_item9")
    if item is None:
        return "-"
    return str(item)


def _streak_label(row: dict) -> str:
    if row["last_mood"] is None:
        return "-"
    streak = row["low_streak"]
    if streak == 0:
        return "0"
    unit = "day" if streak == 1 else "days"
    return f"{streak} {unit}"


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


def _clip(text: str, width: int) -> str:
    if len(text) <= width:
        return text
    return text[: width - 1] + "…"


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
        if raw.lower() == "q":
            raise prompts.Back
        if raw.isdigit() and lo <= int(raw) <= hi:
            return int(raw)
        prompts.fail(f"Please enter a whole number between {lo} and {hi}.")
