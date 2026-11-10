# TherapyLink: data shapes and conventions

This file is the contract between the six of us, and the code skeleton follows
it exactly. From now on it changes only through a pull request that changes
this file **and** the code and seed data together, with one line at the top of
the PR saying what changed and why. If this file and the seed data ever
disagree, the seed data is right and this file gets fixed.

Custodian: P1 (this file and `app/storage/seed.py`).

---

## 1. Layers

```
app/cli/       menus: print, read input (only through cli/prompts.py), show results
   │ calls
app/services/  business rules: permissions, validation, state changes, emails, statistics
   │ uses
app/models/    dataclasses with to_dict() / from_dict()
   │ saved by
app/storage/   Repository (the only code that touches data/*.json) and the seed data
app/utils/     constants, dates, errors, validators - shared by every layer
```

- Menus call services only. They never open files or use the Repository.
- Services touch files only through the Repository. They never `print()` or `input()`.
- A menu action is a function `action(session, s)`; `s` is the `Services` bundle
  (section 5).

## 2. Conventions

| Topic | Rule |
|---|---|
| Ids | Integers given out by `Repository.add()`, from 1 in each collection, **never reused** (each file stores `next_id`). Services never invent ids. In the dataclasses `id` is the **last** field, default `None` = not saved yet. |
| Dates | `"YYYY-MM-DD"` |
| Date-times | `"YYYY-MM-DDTHH:MM:SS"`, naive local time, no time zones. Appointments start on the hour. |
| Conversions | Only in `app/utils/dates.py`, using `isoformat()` / `fromisoformat()`, never `strptime`. Call it through the module: `from app.utils import dates`, then `dates.now()`. Tests freeze the clock by patching `dates.now` and `dates.today`. |
| Repository language | Plain dicts in and out. Every dict it returns is a copy. |
| Service language | Dataclasses in and out, except the summary dicts in section 5. |
| Missing values | `None` for an absent id, date or number; `""` for absent text; `[]` for an absent list. |
| Record fields | Every record carries every field of **its own class**. In `users.json` a patient has the patient fields and an admin does not. `from_dict()` ignores unknown keys and uses defaults for missing ones. |
| Enumerated values | Always the names in `constants.py`: `Role`, `Status`, `SlotStatus`, `Event`, `EmailStatus`, `Collection`. Never type the string itself. |
| Collections | `users`, `appointments`, `moods`, `journals`, `email_log` (`Collection.ALL`). An unknown name raises `ValueError`, so a typo such as `"mood"` fails loudly. |
| Ordering | `list()` and `find()` return records in the order they were added. Any other order is the service's job, done explicitly. |
| Validation | Services validate with `validators.py`; the Repository trusts what it is given. Menus also pass the validator to `prompts.ask()` so the user is asked again straight away. |
| Errors | Services raise an `AppError` subclass whose message is a sentence for the user. `run_menu()` prints it as `[x] message`. The user never sees a traceback. |
| Disabled users | Every service write starts with `self._require_active()`. A disabled user can still log in and look around (the view-only reading of A-d; see section 7, point 12). |
| Emails | The service that changes an appointment's state sends the emails: `BookingService.confirm()` and `cancel()` call `email.notify_appointment()`. A menu never sends email. |
| Menus and numbers | Menus turn the numbers the user typed into values before calling a service. Services never receive a screen position. |
| Keys | Menu options are numbers from 1; there is no `0`. At every menu and question `b` = back one step (`prompts.Back`) and `q` = log out (`prompts.LogOut`, caught in `app.start_session`); at the login screen `q` quits. Every prompt has the form `question [what you can type]: `, where the brackets list the answers, then `Enter = ...`, then `b = back, q = log out` (e.g. `Delete this user? [y/n, Enter = no, b = back, q = log out]: `). Letters may be typed in upper or lower case; other information goes in round brackets (`First name (now: Alice)`). Use `prompts.ask*` and `run_menu` and you get both for free; never call `input()` yourself. |
| Paths | From `constants.py`. All runtime output lives under `data/`: `data/*.json`, `data/outbox/`, `data/exports/` and `data/logs/app.log`. Never commit `data/` or `config.json`. |
| Text files | Always `open(..., encoding="utf-8")`. Windows does not default to UTF-8, and names such as Chloé must survive. |
| Python | 3.9 compatible: `Optional[int]` rather than `int | None`, `List[str]` from `typing`, and no `match`. CI runs 3.10 and 3.12; add the lab's version once it is confirmed. |

## 3. Data files

Every `data/<collection>.json` looks like this:

```json
{"next_id": 13, "items": [ {"id": 1, "...": "..."}, {"id": 2, "...": "..."} ]}
```

### users.json: one list, all three roles

```json
{"id": 5, "username": "patient1", "password": "", "role": "patient",
 "first_name": "Alice", "last_name": "Smith", "email": "alice.smith@example.com",
 "is_disabled": false, "created_at": "2026-09-12T09:00:00",
 "emergency_email": "john.smith@example.com", "mhwp_id": 2,
 "conditions": ["Anxiety"],
 "notes": [{"date": "2026-10-28", "author": "Ben Jones",
            "text": "First session. Discussed sleep routine and current stressors."}]}

{"id": 2, "username": "mhwp1", "password": "", "role": "mhwp",
 "first_name": "Ben", "last_name": "Jones", "email": "ben.jones@example.com",
 "is_disabled": false, "created_at": "2026-09-12T09:00:00",
 "specialisation": "Cognitive behavioural therapy"}

{"id": 1, "username": "admin", "password": "", "role": "admin",
 "first_name": "Sam", "last_name": "Taylor", "email": "admin@example.com",
 "is_disabled": false, "created_at": "2026-09-12T09:00:00"}
```

Conditions (M-d) and notes (M-c) live inside the patient record. Notes are only
ever appended.

### appointments.json

```json
{"id": 7, "patient_id": 5, "mhwp_id": 2,
 "start": "2026-11-12T14:00:00", "end": "2026-11-12T15:00:00",
 "status": "REQUESTED", "cancelled_by": null, "reason": "",
 "created_at": "2026-11-09T14:16:00"}
```

`status` is one of `REQUESTED`, `CONFIRMED` or `CANCELLED`. The allowed moves are
REQUESTED → CONFIRMED, REQUESTED → CANCELLED and CONFIRMED → CANCELLED.
`cancelled_by` is the id of the user who cancelled. Every slot is 60 minutes, on
the hour, Monday to Friday, with the first slot at 9:00 and the last at 16:00.

### moods.json: (patient_id, date) is unique

```json
{"id": 31, "patient_id": 5, "date": "2026-11-09", "level": 3,
 "comment": "Slept badly", "created_at": "2026-11-09T21:02:00"}
```

`level` runs from 1 to 6, following Figure 1 of the brief: 6 Very good (dark
green), 5 Good (light green), 4 Neutral (yellow), 3 Low (orange), 2 Bad (red),
1 Very bad (dark red). See `constants.MOOD_LEVELS` and `MOOD_COLOURS_HEX`.

### journals.json

```json
{"id": 12, "patient_id": 5, "timestamp": "2026-11-09T21:14:00",
 "text": "Walked by the river after work.\nFelt calmer than yesterday."}
```

### email_log.json: every attempt, sent or not

```json
{"id": 4, "timestamp": "2026-11-09T14:16:00", "to": "alice.smith@example.com",
 "subject": "Appointment confirmed: Thu 12 Nov 2026 14:00",
 "status": "outbox", "error": "no SMTP configuration found"}
```

### resources/meditations.json: read only, shipped with the code

This file is a plain JSON list. Its ids are written by hand, and its tags come
only from `constants.RESOURCE_TAGS`.

```json
[{"id": 1, "title": "Body Scan for Sleep", "source": "freemindfulness.org",
  "url": "https://www.freemindfulness.org/download", "minutes": 12, "kind": "audio",
  "tags": ["sleep", "relaxation", "body-scan"],
  "description": "A guided body scan to help with getting to sleep."}]
```

### config.json: local only, never committed

Copy `config.example.json` to `config.json` and fill it in to send real emails.
Without it, emails are written to `data/outbox/`. P6 owns these keys.

## 4. Errors (`app/utils/errors.py`)

| Class | When |
|---|---|
| `AppError` | Base class; its message is shown to the user |
| `ValidationError` | Bad format or value: an impossible date, a mood of 7, a made-up condition |
| `PermissionDenied` | Disabled account, wrong role, not your patient, admin accounts |
| `NotFound` | User or record no longer exists |
| `AlreadyExists` | Mood already logged today, slot taken, same allocation again |
| `InvalidState` | Wrong appointment state, e.g. confirming a cancelled one |
| `AuthError` | Wrong username or password |
| `DataFileError` | A data file is damaged or cannot be written; the message says to run `--reset` |

`NotImplementedError` is only for code that has not been written yet. The menus
show it as "Coming soon".

## 5. Shapes passed between people

| Shape | From → to | Exactly |
|---|---|---|
| `Session` | auth → everyone | dataclass, one field `user` (a `Patient`, `MHWP` or `Admin`) |
| `Services` | `cli/app.py` → every menu action as `s` | `auth users admin patient resources email booking mhwp analytics data_dir` |
| Constructors | `build_services()` | `XService(repo, session)` for users, admin, patient, mhwp, analytics; `BookingService(repo, session, email)`; `EmailService(repo, config_path, outbox_dir)`; `ResourceService(catalog_path)`; `AuthService(repo)` |
| `Slot` | booking → calendar view | dataclass: `start: datetime`, `status: SlotStatus.*`, `appointment_id: Optional[int]`, `mine: bool` |
| `pick_slot()` | calendar view → booking menu | a `datetime` for a free slot, `"next"` / `"prev"` to change week; `b` raises `Back`, `q` raises `LogOut` |
| `patient_summary()` | analytics → dashboard | `{"patient": Patient, "last_mood": Optional[int], "avg7": Optional[float], "low_streak": int, "next_appointment": Optional[datetime]}`; no data → `None`, which the menu shows as `-` |
| `admin_summary()` | analytics → admin summary | `{"patients": int, "mhwps": int, "unallocated": int, "disabled": int, "per_mhwp": [{"mhwp": MHWP, "patients": int, "confirmed_this_week": int}]}`; the week runs Monday to Sunday |
| `record()` | mhwp → records menu | `{"patient": Patient, "conditions": [str], "notes": [dict], "recent_moods": [MoodEntry]}` |
| `email.send()` | email → anyone | returns `"sent"` or `"outbox"`, never raises, always appends to `email_log` |
| `notify_appointment(appt, event)` | booking → email | `event` is `Event.CONFIRMED` or `Event.CANCELLED`; returns `[patient_status, mhwp_status]` |
| `search()` | resources → patient menu | `List[Resource]`, best match first, ties broken by title A-Z |
| Mood frame | inside analytics | pandas DataFrame, `DatetimeIndex` named `date`, one int64 column `level` |
| `deletion_impact()` / `delete_user()` | users → users menu | `{"appointments": int, "moods": int, "journals": int, "patients_unallocated": int}` |

## 6. Who owns which file

| Owner | Files |
|---|---|
| P1 | `main.py`, `app/storage/*`, `app/models/*`, `app/services/auth.py`, `app/services/users.py`, `app/cli/users_menu.py`, `schema.md`; skeleton files `constants.py`, `dates.py`, `errors.py`, `services/base.py` (changes by PR) |
| P2 | `app/utils/validators.py`, `app/cli/prompts.py`, `app/cli/app.py`, `app/cli/admin_menu.py`, `app/services/admin.py` |
| P3 | `app/services/patient.py`, `app/services/resources.py`, `app/cli/patient_menu.py`, `resources/meditations.json` |
| P4 | `app/services/booking.py`, `app/cli/booking_menu.py`, `app/cli/calendar_view.py`, `tests/acceptance_checklist.md` |
| P5 | `app/services/analytics.py`, `app/cli/dashboard_menu.py`, `app/cli/mhwp_menu.py`, `app/cli/charts.py` |
| P6 | `app/services/mhwp.py`, `app/services/email.py`, `app/cli/records_menu.py`, `config.example.json` |

Each owner also owns `tests/test_<their module>.py`. A test that is waiting for
code carries `@todo("Px")`. Deleting that line is the last step of a feature.

## 7. Decisions made while building the skeleton (differences from plan v2)

1. Data files are `{"next_id", "items"}`, not a bare list, so an id is never
   reused, even after the newest record is deleted.
2. User records carry only their own role's fields. Plan v2 asked for every
   field on every user, but `Admin(**d)` would crash on `emergency_email`.
3. `id` is the last dataclass field and defaults to `None`, so a service can
   build a record before the Repository gives it an id.
4. `Role`, `Status` and the other enumerations live in `constants.py`.
   `models/appointment.py` re-exports `Status`.
5. `BookingService(repo, session, email)`: booking needs the email service in
   order to send the emails itself.
6. Role menus only list options. Each owner's screens live in their own file:
   `users_menu.py` (P1), `booking_menu.py` (P4) and `dashboard_menu.py` (P5) are
   new. In plan v2, P1's, P4's and P5's screens would have had to go into other
   people's files.
7. All runtime output goes under `data/`, including `data/logs/app.log`. Plan v2
   said `logs/` in one place and `data/logs/` in another.
8. `dates.py` uses `parse_date` / `parse_datetime` instead of `from_str`, and
   adds `week_bounds` and `human_short`.
9. `pick_slot()` returns `"next"` / `"prev"`. Plan v2 returned `None` for both,
   so the caller could not tell them apart.
10. `Services` includes `data_dir`, so P5 can write charts to `data/exports/`.
11. Tier-3 mock: `EmailService.notify_appointment` returns `["outbox", "outbox"]`
    without sending anything. P6 removes it by the end of week 2.
12. **Open question for the group:** the brief says a disabled user "can
    login/logout but no change can be made. All features are disabled." The
    skeleton follows plan v2 (view only; every write refused). The stricter
    reading would show a disabled user only "Log out"; that is a few lines in
    `cli/app.py` if we choose it.
13. The empty extension files (`models/assessment.py`, `services/assessment.py`,
    `services/export.py`, `services/messages.py`, `resources/questionnaires.json`,
    `tests/test_assessment.py`) were left untouched. Decide at the week-2 review,
    and delete the unused ones before submission.
14. Keys: plan v2 used `0` for back / log out and `q` for back. Now `b` = back
    and `q` = log out everywhere, and there is no `0` (see section 2, "Keys").
    Every prompt also shows its keys in the same format: `question [answers, Enter = ..., b = back, q = log out]: `.
