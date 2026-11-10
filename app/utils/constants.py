"""Shared constants: values that every module takes from here instead of inventing.

Changing anything in this file changes behaviour for everybody, so it changes
only through a pull request that says why (see schema.md).
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths. Worked out from this file's location, so the program behaves the same
# whichever folder it is started from.
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"              # created at run time, never committed
RESOURCES_DIR = PROJECT_ROOT / "resources"    # shipped with the code, read only
MEDITATIONS_FILE = RESOURCES_DIR / "meditations.json"
CONFIG_FILE = PROJECT_ROOT / "config.json"    # local SMTP settings, never committed

# Folders inside the data folder. Code is given the data folder as an argument
# (tests use a temporary one) and joins these names onto it.
OUTBOX_DIR_NAME = "outbox"     # emails that could not be sent
EXPORTS_DIR_NAME = "exports"   # generated files such as mood charts
LOGS_DIR_NAME = "logs"
LOG_FILE_NAME = "app.log"


# ---------------------------------------------------------------------------
# Enumerated values. Always use these names; never type the string itself.
# ---------------------------------------------------------------------------
class Role:
    ADMIN = "admin"
    MHWP = "mhwp"
    PATIENT = "patient"
    ALL = (ADMIN, MHWP, PATIENT)


class Status:
    """Appointment status, stored in appointments.json."""
    REQUESTED = "REQUESTED"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    ALL = (REQUESTED, CONFIRMED, CANCELLED)


class SlotStatus:
    """Status of one calendar slot (booking -> calendar view). Never stored."""
    FREE = "free"
    REQUESTED = "requested"
    CONFIRMED = "confirmed"
    PAST = "past"


class Event:
    """What happened to an appointment (booking -> email.notify_appointment)."""
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class EmailStatus:
    """Result of email.send(), also stored in email_log.json."""
    SENT = "sent"
    OUTBOX = "outbox"


class Collection:
    """Repository collection names. Each one is also a file: data/<name>.json"""
    USERS = "users"
    APPOINTMENTS = "appointments"
    MOODS = "moods"
    JOURNALS = "journals"
    EMAIL_LOG = "email_log"
    ALL = (USERS, APPOINTMENTS, MOODS, JOURNALS, EMAIL_LOG)


# ---------------------------------------------------------------------------
# Mood scale: Figure 1 of the brief (six faces). 6 is the best, 1 the worst.
# ---------------------------------------------------------------------------
MOOD_MIN = 1
MOOD_MAX = 6
MOOD_LEVELS = {
    6: ("Very good", "dark green"),
    5: ("Good", "light green"),
    4: ("Neutral", "yellow"),
    3: ("Low", "orange"),
    2: ("Bad", "red"),
    1: ("Very bad", "dark red"),
}
MOOD_COLOURS_HEX = {   # the same six colours for HTML charts
    6: "#1e7b34",
    5: "#8cc63f",
    4: "#f7d117",
    3: "#f39200",
    2: "#e2231a",
    1: "#a1141b",
}

# ---------------------------------------------------------------------------
# Conditions an MHWP picks from (M-d). Based on the NHS mental health
# conditions index: https://www.nhs.uk/mental-health/conditions/
# ---------------------------------------------------------------------------
CONDITIONS = [
    "Anxiety", "Depression", "PTSD", "OCD", "Bipolar disorder",
    "Panic disorder", "Eating disorder", "Insomnia", "Stress", "Phobia",
]

# Closed tag vocabulary for resources/meditations.json (P-d). An open-ended
# vocabulary is how a keyword search quietly stops matching anything.
RESOURCE_TAGS = [
    "sleep", "anxiety", "stress", "breathing", "focus",
    "relaxation", "body-scan", "mindfulness", "grounding", "self-compassion",
]

# ---------------------------------------------------------------------------
# Working calendar (P-e, M-a): Monday to Friday, hourly slots from 9:00;
# the last slot starts at 16:00.
# ---------------------------------------------------------------------------
WORK_DAYS = (0, 1, 2, 3, 4)   # date.weekday(): Monday is 0
WORK_HOURS = (9, 17)
SLOT_MINUTES = 60

# ---------------------------------------------------------------------------
# Input limits (validators.py and the menus use the same numbers).
# ---------------------------------------------------------------------------
NAME_MIN_LEN = 2
NAME_MAX_LEN = 40
EMAIL_MAX_LEN = 100
MOOD_COMMENT_MAX_LEN = 500
JOURNAL_MAX_LEN = 5000
NOTE_MAX_LEN = 1000
SPECIALISATION_MAX_LEN = 60
REASON_MAX_LEN = 200
