from __future__ import annotations
from typing import TYPE_CHECKING

# cli/prompts.py (P2) is the ONLY place that calls input(). Every ask_* function loops until
# the answer is valid, returns None for a skipped optional prompt, and raises Back on "0".
from app.cli.prompts import (
    Back,
    ask_email,
    ask_int,
    ask_multiline,
    ask_name,
    ask_text,
    ask_yes_no,
    fail,
    info,
    ok,
    pause,
    print_menu,
    show_table,
    warn,
)

from app.services.analytics import format_trend_summary
from app.cli import assessment_menu
from app.cli import safety_menu
from app.cli import waiting_list_menu

from app.utils.constants import MOOD_LEVELS   # {6: ("Very good", "dark green"), etc}
from app.utils.dates import datetime_from_str, human   # "2026-11-29T21:14" -> "Sun 29 Nov 2026 21:14"
from app.utils.errors import AlreadyExists, AppError

from app.cli.calendar_view import show_week
from datetime import date, datetime, timedelta



if TYPE_CHECKING:
    from app.cli.app import Services

#MENU LOOP
def _menu_loop(title: str, action_menu: dict, s: Services) -> None:
    """Shows a numbered menu until the user picks 0.

    action_menu maps number to (label,handler). Handler is a func that takes the Services bundle.
    0 has no handler, means "go back"/"quit" (log out on main menu)
    """
    while True:
        print_menu(title, {key: label for key, (label, _handler) in action_menu.items()})
        try:
            choice = ask_int(
                f"Choose [{min(action_menu)}-{max(action_menu)}]: ",
                min(action_menu),
                max(action_menu),
            )
        except Back:
            return                      # 0 goes back one level
        if choice == 0:
            return

        try:
            action_menu[choice][1](s)   # call the handler for this number
        except Back:
            continue                    # user typed 0 inside the action: show the menu again
        except AppError as error:
            # Every business error (validation, permission, not found, damaged file...)
            # subclasses AppError (utils/errors.py), so ONE except covers them all.
            # The service wrote the message for the user; we just show it.
            fail(str(error))

def run(s: Services) -> None:
    """Entry point. cli/app.py calls this through ROLE_MENUS["patient"](services)."""
    # s.patient is the PatientService that app.build_services made for this login.
    # .user is the logged-in Patient object (set in BaseService.__init__).
    if s.patient.user.is_disabled:
        # Disabled users CAN log in (brief), but every write is refused by the service.
        warn("Your account is disabled. You can view your data but cannot change anything.")

    _show_exercises_for_today(s)
    
    _menu_loop(
        "PATIENT MENU",
        {
            1: ("My profile", profile_action),
            2: ("My mood", mood_menu_action),
            3: ("Journal", journal_menu_action),
            4: ("Questionnaires", questionnaire_menu_action),
            5: ("My safety plan", safety_plan_menu_action),
            6: ("Meditation resources", resources_menu_action),
            7: ("Appointments", appointments_menu_action),
            8: ("Waiting list", waiting_list_menu.run),
            0: ("Log out", None),
    },
    s,
)

def safety_plan_menu_action(s: Services) -> None:
    safety_menu.run(s)


def resources_menu_action(s: Services) -> None:
    """Compatibility name used by the patient menu."""
    meditation_search_action(s)

#helpers
RECENT_MOOD_DAYS = 7    # "recent" moods for recommendations = the last week


def _show_exercises_for_today(s: Services) -> None:
    """Print up to 3 recommended exercises when the patient menu opens (extension).

    Never blocks the menu: with no catalogue, no matches, or any AppError, it prints nothing.
    """
    if s.resources is None:
        return
    try:
        picks = s.resources.recommend(s.patient.user, s.patient.list_moods(RECENT_MOOD_DAYS))
    except AppError:
        return
    if not picks:
        return
    info("Exercises for today:")
    for resource in picks:
        print(f"  - {_shorten(resource.title, MAX_TITLE_LENGTH)} ({resource.source}, {resource.minutes} min)")
    print("  Open Meditation resources (option 6) to search for more.")
    print()

def _mood_label( level: int) -> str:
    """Displays mood level with colour name"""
    name, colour  = MOOD_LEVELS[level]     # MOOD_LEVELS values are (name, colour) tuples
    return f"{name} ({colour})"

def _refuse_if_disabled(s: Services) -> bool:
    """Returns True if the user is disabled, and shows a warning. False otherwise."""
    if s.patient.user.is_disabled:
        fail("Your account is disabled. You cannot change anything.")
        return True
    return False

#------------------------------------------------------------------------------------------------------------------------------
# 1. Profile  (P-a)  ->  PatientService.my_mhwp(), update_profile()

def profile_action(s: Services) -> None:
    user = s.patient.user
    mhwp = s.patient.my_mhwp()

    print(f"Name:                    {user.full_name()}")
    print(f"Username:                {user.username}")
    print(f"Email:                   {user.email}")
    print(f"Emergency contact email: {user.emergency_email}")

    if mhwp is None:
        print("Your MHWP:                not allocated yet")
    else:
        print(f"Your MHWP:               Dr {mhwp.first_name} {mhwp.last_name}")

    if not ask_yes_no("Edit your profile? (y/N): "):
        return
    if _refuse_if_disabled(s):
        return

    print("Press Enter to keep a value, 0 to cancel, or type a new value.")
    fields = [
        ("First name", "first_name", ask_name),
        ("Last name", "last_name", ask_name),
        ("Email", "email", ask_email),
        ("Emergency contact email", "emergency_email", ask_email),
    ]

    changes = {}
    for label, attribute, ask_function in fields:
        current = getattr(user, attribute)  # show the current value in brackets
        value = ask_function(f"{label} [{current}]: ", optional=True)
        if value is not None:               # only send what the user changed
            changes[attribute] = value

    if not changes:
        info("No changes made.")
        return
    s.patient.update_profile(**changes)     # validates again, saves, syncs the session
    ok("Profile updated")


#------------------------------------------------------------------------------------------------------------------------------
# 2. Mood  (P-b)  ->  PatientService.log_mood(), mood_today(), list_moods()

def mood_menu_action(s: Services) -> None:
    _menu_loop(
        "MOOD",
        {
            1: ("Log today's mood", log_mood_action),
            2: ("View my mood history", mood_history_action),
            3: ("Mood trend", mood_trend_action),
            0: ("Back", None),
        },
        s,
    )

def log_mood_action(s:Services) -> None:
    if _refuse_if_disabled(s):
        return

    print("How are you feeling today?")
    for level in sorted(MOOD_LEVELS, reverse = True):     # 6 down to 1, best first
        print(f"    {level}  {_mood_label(level)}")
    lowest, highest = min(MOOD_LEVELS), max(MOOD_LEVELS)
    level = ask_int(f"Your mood [{lowest}-{highest}, 0 to go back]: ", lowest, highest)
    comment = ask_text("Comment (optional, Enter to skip): ", optional=True, max_len=500)

    try:
        entry = s.patient.log_mood(level, comment)      # None comment is handled by the service
        ok(f"Saved: {entry.date}  {_mood_label(entry.level)}")
    except AlreadyExists:
        # The service can't ask questions, so it raised. WE ask, then call again with
        # overwrite=True. (Any other AppError is NOT caught here, so it goes to the loop.)
        current = s.patient.mood_today()
        shown = MOOD_LEVELS[current.level][0] if current else "mood"   # name only: avoids "(Low (orange))"
        if not ask_yes_no(f"You already logged a mood today ({shown}). Overwrite? [y/N]: "):
            info("Kept your existing mood.")
            return
        entry = s.patient.log_mood(level, comment, overwrite=True)
        ok(f"Updated: {entry.date}  {_mood_label(entry.level)}")
    message = s.patient.crisis_check(entry.level)  # returns None if not a crisis, else the CRISIS_TEXT
    if message is not None:
        warn(message)
        status = s.patient.notify_mhwp_of_crisis(entry)  # send email to the MHWP if the patient has one
        if status == "sent":
            info("Your MHWP has been notified of your low mood. They will reach out to you soon.")
        elif status == "outbox":
            warn("Your MHWP could not be notified right now. Please contact them directly, or use one of the services above.")

def mood_trend_action(s: Services) -> None:
    """Show the 7-day and 30-day averages, the longest low streak, and the trend."""
    analytics = getattr(s, "analytics", None)
    if analytics is None:
        info("Mood trend is unavailable.")
        return
    summary = analytics.patient_summary(s.patient.user.id)
    print(format_trend_summary(summary))
    pause()


def mood_history_action(s: Services) -> None:
    moods = s.patient.list_moods()                    # newest first, last 30 days incl. today
    if not moods:
        info("You have not logged any moods in the last 30 days.")
        return
    rows = []
    for mood in moods:                        # people expect the newest at the top
        name, colour = MOOD_LEVELS[mood.level]
        rows.append([mood.date, mood.level, name, colour, mood.comment])
    show_table(["Date", "Level", "Mood", "Colour", "Comment"], rows)   # prompts.show_table aligns columns
    print(f"({len(moods)} {'entry' if len(moods) == 1 else 'entries'})")   # "1 entry", "2 entries"
    pause()




#------------------------------------------------------------------------------------------------------------------------------
# 3. Journal  (P-c)  ->  PatientService.add_journal(), list_journals()

def journal_menu_action(s: Services) -> None:
    _menu_loop(
        "JOURNAL",
        {
            1: ("Write a new entry", write_journal_action),
            2: ("Read my entries", read_journals_action),
            0: ("Back", None)
        },
        s,

    )

def write_journal_action(s: Services) -> None:
    if _refuse_if_disabled(s):
        return
    try:
        # Prints the instruction, reads lines until an empty line, returns them joined by
        # newlines. If NOTHING was typed it raises Back (that is how "leave it empty to cancel" works).
        text = ask_multiline("Write your entry. Finish with an empty line. Leave it empty to cancel.")
    except Back:
        info("Nothing entered, not saved") # empty is not an error (plan's validation table)
        return

    entry = s.patient.add_journal(text)    # appends a NEW entry with the current timestamp
    ok(f"Saved ({human(datetime_from_str(entry.timestamp))}).")    # ISO string -> datetime -> readable

def read_journals_action(s: Services) -> None:
    entries = s.patient.list_journals()
    if not entries:
        info("You have no journal entries yet.")
        return

    for entry in entries:
        print(human(datetime_from_str(entry.timestamp)))
        for line in entry.text.splitlines():
            print(f"    {line}")
        print()
    print(f"({len(entries)} {'entry' if len(entries) == 1 else 'entries'})")
    pause()

#------------------------------------------------------------------------------------------------------------------------------
# 6. Meditation resources  (P-d)  ->  ResourceService.search(), open()

MAX_RESULTS_SHOWN = 10      # search() sorts best first, so cutting the list drops only the weakest

MAX_TITLE_LENGTH = 100       # longest title shown in the table, including the " . . ." ending
TRUNCATION_MARK = " . . ."


def _shorten(text: str, limit: int = MAX_TITLE_LENGTH) -> str:
    """Truncates a string to the limit, adding " . . ." if it was too long. Strips trailing whitespace."""
    
    if len(text) <= limit:
        return text
    return text[: limit - len(TRUNCATION_MARK)].rstrip() + TRUNCATION_MARK

def meditation_search_action(s: Services) -> None:
    """Search the meditation catalogue and optionally open a selected resource."""
    if s.resources is None:
        fail("Meditation resources are unavailable right now.")
        return

    print("Search guided meditations by keyword, for example: sleep, stress, breathing, anxiety, focus.")
    print("These are general wellbeing exercises, not medical advice or a replacement for professional care.")

    while True:
        keyword = ask_text("Search [0 to go back]: ", max_len=100) # 0 raises Back -> menu loop
        try:
            results = s.resources.search(keyword)
        except AppError as error:
            fail(str(error))
            continue

        if not results:
            info(f"No meditations match '{keyword}'. Try sleep, stress, breathing or anxiety.")
            continue

        shown = results[:MAX_RESULTS_SHOWN]
        rows = [[number, _shorten(r.title), r.source, f"{r.minutes} min", r.kind]
             for number, r in enumerate(shown, start=1)]
        show_table(["No.", "Title", "Source", "Length", "Kind"], rows)

        if len(results) > len(shown):
            info(f"Showing the best {len(shown)} of {len(results)} results. Refine your search to see more.")

        choice = ask_int(
            f"Choose a resource [1-{len(shown)}, Enter to search again]: ",
            1,
            len(shown),
            optional=True,                # Enter -> None -> search again
        )
        if choice is None:
            continue

        resource = shown[choice - 1]
        print(f"\n{resource.title} ({resource.minutes} min, {resource.kind}) - {resource.source}")
        if resource.description:
            print(resource.description)
        print(f"Link: {resource.url}")                  # shown so it can be copied if no browser opens

        if not ask_yes_no("Open it in your browser now? [y/N]: ", default=False):
            continue
        try:
            s.resources.open(resource)
            ok("Opened in your browser.")
        except AppError as error:                       # message includes the link
            fail(str(error))
        return

def questionnaire_menu_action(s: Services) -> None:
    assessment_menu.run(s)


def safety_plan_menu_action(s: Services) -> None:
    safety_menu.run(s)


def resources_menu_action(s: Services) -> None:
    """Compatibility name used by the patient menu."""
    meditation_search_action(s)


# ------------------------------------------------------------
# 6. Appointments — BookingService


def appointments_menu_action(s: Services) -> None:
    _menu_loop(
        "APPOINTMENTS",
        {
            1: ("Book an appointment", book_appointment_action),
            2: ("View my appointments", list_appointments_action),
            3: ("Reschedule an appointment", reschedule_action),
            4: ("Cancel an appointment", cancel_appointment_action),
            0: ("Back", None),
        },
        s,
    )

def _select_slot(s: Services):
    mhwp_id = s.patient.user.mhwp_id

    if mhwp_id is None:
        info("You have not been allocated an MHWP.")
        return None

    today = date.today()
    monday = today - timedelta(days=today.weekday())

    return show_week(s.booking, mhwp_id, monday)


def _select_appointment(s: Services):
    now = datetime.now()

    appointments = [
        a for a in s.booking.for_patient(s.patient.user.id)
        if a.status in ("REQUESTED", "CONFIRMED")
        and datetime_from_str(a.start) > now
    ]

    appointments.sort(key=lambda a: datetime_from_str(a.start))

    if not appointments:
        info("You have no upcoming active appointments.")
        return None

    for i, appointment in enumerate(appointments, 1):
        start = datetime_from_str(appointment.start)

        print(
            f"{i}. {start.strftime('%d/%m/%Y')} "
            f"at {start.strftime('%H:%M')} "
            f"— {appointment.status}"
        )

    choice = ask_int(
        f"Select appointment [1-{len(appointments)}, 0 to go back]: ",
        1,
        len(appointments),
    )

    return appointments[choice - 1]


def book_appointment_action(s: Services) -> None:
    if _refuse_if_disabled(s):
        return

    slot = _select_slot(s)
    if slot is None:
        return

    appointment = s.booking.request(
        s.patient.user.mhwp_id,
        slot.start,
    )

    ok(
        f"Appointment requested for "
        f"{human(datetime_from_str(appointment.start))}."
    )


def list_appointments_action(s: Services) -> None:
    appointments = s.booking.for_patient(s.patient.user.id)

    if not appointments:
        info("You have no appointments.")
        return

    now = datetime.now()
    upcoming = []
    history = []

    for appointment in appointments:
        start = datetime_from_str(appointment.start)

        if start > now and appointment.status in (
            "REQUESTED", "CONFIRMED"
        ):
            upcoming.append(appointment)
        else:
            history.append(appointment)

    upcoming.sort(
        key=lambda a: datetime_from_str(a.start)
    )

    history.sort(
        key=lambda a: datetime_from_str(a.start),
        reverse=True,
    )

    def appointment_rows(items):
        rows = []

        for appointment in items:
            start = datetime_from_str(appointment.start)

            rows.append([
                appointment.id,
                start.strftime("%d/%m/%Y"),
                start.strftime("%H:%M"),
                appointment.status,
            ])

        return rows

    headers = ["ID", "Date", "Time", "Status"]

    print("\nUPCOMING APPOINTMENTS")

    if upcoming:
        show_table(headers, appointment_rows(upcoming))
    else:
        info("You have no upcoming appointments.")

    print("\nAPPOINTMENT HISTORY")

    if history:
        show_table(headers, appointment_rows(history))
    else:
        info("You have no appointment history.")

def reschedule_action(s: Services) -> None:
    if _refuse_if_disabled(s):
        return

    appointment = _select_appointment(s)
    if appointment is None:
        return

    slot = _select_slot(s)
    if slot is None:
        return

    updated = s.booking.reschedule(
        appointment.id,
        slot.start,
    )
    ok(
        f"Appointment rescheduled to "
        f"{human(datetime_from_str(updated.start))}."
    )


def cancel_appointment_action(s: Services) -> None:
    if _refuse_if_disabled(s):
        return

    appointment = _select_appointment(s)
    if appointment is None:
        return

    if not ask_yes_no("Cancel this appointment? [y/N]: "):
        return

    s.booking.cancel(appointment.id)
    ok("Appointment cancelled.")
