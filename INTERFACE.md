## DISCLAIMER: The contents of this file have been written with the assistance of AI

# Shared interfaces

User constructors initialise their fields, including `self.role = self.ROLE`
through `User.__init__`. Methods that are not yet implemented raise
`NotImplementedError`.

## Models

`app/models/` defines `User`, `Admin`, `MHWP`, `Patient`, `Appointment`,
`MoodEntry`, `JournalEntry`, `Assessment`, `Resource` and `SafetyPlan`. Constructor
parameters specify the fields. Saved records provide
`to_dict() -> dict` and `from_dict(data: dict)` interfaces. The read-only
`Resource` class provides `from_dict(data: dict) -> Resource` only.
`user_from_dict(data)` selects the appropriate user subclass.

## Storage

`Repository(data_folder)` manages these collections: `users`,
`appointments`, `moods`, `journals`, `assessments`, `email_log` and `safety_plans`.

| Method                             | Return value                 |
| ---------------------------------- | ---------------------------- |
| `get_all(collection)`              | List of record dictionaries  |
| `get(collection, record_id)`       | Record dictionary or `None`  |
| `find(collection, **conditions)`   | Matching record dictionaries |
| `add(collection, record)`          | New record ID                |
| `update(collection, record)`       | `None`                       |
| `delete(collection, record_id)`    | `None`                       |
| `get_user_by_username(username)`   | User dictionary or `None`    |
| `delete_user_and_records(user_id)` | `None`                       |
| `delete_all()`                     | `None`                       |

Writes go to a temporary file before replacing the saved file. Read/write
failures and damaged records raise `DataFileError`; an unknown collection
name raises `ValueError`.

Deleting a patient also removes their appointments, moods, journals,
assessments and safety plan. Deleting an MHWP removes their appointments and unallocates
their patients; the patients' records are retained.

## Admin service

`AdminService` in `app/services/admin.py` provides user listings, allocation,
editing, account status changes and deletion. `AdminService(repo, session)`
raises `PermissionDenied` unless `session.user` is an administrator.

| Method                            | Return value                             |
| --------------------------------- | ---------------------------------------- |
| `list_patients()`                 | List of `Patient` objects, surname order |
| `list_mhwps()`                    | List of `MHWP` objects, surname order    |
| `list_users()`                    | Patients and MHWPs, surname order        |
| `allocate(patient_id, mhwp_id)`   | Updated `Patient`                        |
| `edit_user(user_id, **fields)`    | Updated `User`                           |
| `set_disabled(user_id, disabled)` | Updated `User`                           |
| `delete_user(user_id)`            | `None`                                   |

All three listings include disabled users, because the administrator needs
them in order to re-enable an account. `list_users` merges the other two and
sorts the result, so the menus that pick any user — edit, enable or disable,
and delete — offer one alphabetical list rather than every patient followed by
every MHWP. All three sort on the surname alone, so users who share a surname
keep the order they were added in. `allocate` raises `NotFound` when either ID is
unknown or belongs to a user of the wrong role, so an MHWP's ID passed as the
patient is refused rather than silently accepted. Allocating a patient to the
MHWP they already have changes nothing: the unchanged `Patient` is returned
before the MHWP ID is looked at. A real reallocation first cancels the
patient's `REQUESTED` and `CONFIRMED` appointments that are still to come with
their previous MHWP, through `BookingService.cancel` with the reason `The
patient has been reallocated`, so both parties are emailed and each freed slot
is offered to the waiting list. Appointments in the past, appointments already
cancelled, and appointments with any other MHWP are left alone. The
cancellations run after both IDs have been validated, so an unknown MHWP ID
cancels nothing. `BookingService.cancel` takes an administrator as the actor
and allows them to cancel an appointment that is not their own, while patients
and MHWPs are still held to their own appointments. Asking for confirmation
belongs to the menu. The allocation is saved before the `Patient` is returned.
Writes call `_require_active()`, so a disabled administrator is refused with
`PermissionDenied`, while `list_patients` and `list_mhwps` do not call it and
stay available: a disabled user can still log in and read, and only changes are
refused.

`edit_user` takes the fields as keyword arguments and changes only the ones it
is given, so an absent field keeps its current value. Each role has its own set
of editable fields: first and last name and email for both roles, plus
`emergency_email` and `conditions` for a patient and `specialisation` for an
MHWP. Any other name, including `username`, `password`, `mhwp_id` and anything
misspelled, raises `ValidationError` rather than being stored, and an
administrator account has no editable fields at all. Every value is validated
again here with the validators below, so a caller that skipped the matching
prompt cannot write an invalid record. An unknown `user_id` raises `NotFound`.
The record is saved before the updated `User` is returned.

`delete_user` raises `NotFound` for an unknown ID and `ValidationError` when
the target is an administrator. For a patient or MHWP, it calls
`Repository.delete_user_and_records`.

## MHWP service

`MHWPService` in `app/services/mhwp.py` manages patient records for Mental Health and Wellbeing Practitioners (MHWPs).

`MHWPService(repo, session)` raises `PermissionDenied` unless the logged-in user
has the MHWP role. It allows practitioners to retrieve their allocated
patients, update predefined mental health conditions, add clinical notes and
access patient records.

| Method                                   | Return value                                                          |
| ---------------------------------------- | --------------------------------------------------------------------- |
| `my_patients()`                          | List of allocated `Patient` objects, sorted alphabetically by surname |
| `set_conditions(patient_id, conditions)` | Updated `Patient`                                                     |
| `add_note(patient_id, text)`             | Updated `Patient`                                                     |
| `record(patient_id)`                     | Dictionary containing patient details and clinical history            |

### Access control

The service constructor enforces the MHWP role. Practitioners can only access
patients allocated to them.

- `NotFound` is raised when a patient does not exist.
- `PermissionDenied` is raised when a patient is not allocated to the practitioner.
- `_require_active()` prevents disabled practitioners from modifying patient
  records. They can still view their patients' records.

### Patient conditions

`set_conditions()` uses `validate_conditions()` to ensure that conditions belong to the predefined list in `app/utils/constants.py`.

Conditions are normalised, duplicates are removed and the updated record is
saved through `Repository`. An empty list clears the patient's conditions.

### Clinical notes

`add_note()` validates the note text and appends a new entry containing:

- `date`: Date the note was created.
- `author`: Full name of the practitioner.
- `text`: Validated note content.

Empty notes are rejected. Existing notes are preserved, and changes are saved immediately.

### Patient record retrieval

`record()` returns a dictionary containing:

- Patient details, including name and contact information.
- Recorded mental health conditions.
- Previous clinical notes.
- Five most recent mood entries.
- Assessment history.

Sensitive authentication information, including password hashes and salts, is excluded from the returned record.

### Records menu

`app/cli/records_menu.py` is opened from the MHWP menu's patient-record action.
It lists the MHWP's assigned patients, lets the practitioner select a record,
and displays patient details, conditions, notes, recent moods and questionnaire
history. Active practitioners can set conditions or add a note. Disabled
practitioners see the same record information in a read-only menu. The record
is reloaded and displayed before each menu prompt, so updates appear
immediately. An `AppError` while loading the record is displayed and closes
this menu.

The menu uses the `MHWPService` instance in `Services.mhwp`; the application
builds this service for MHWP sessions. Unit tests cover patient access,
condition validation and persistence, note creation, disabled-user behavior
and the records menu.
`set_disabled` sets `is_disabled` to the value it is given, so the same call
disables and re-enables, and the menu decides which. An unknown `user_id`
raises `NotFound`, and a user whose role is `admin` raises `ValidationError`:
an administrator who disabled themselves could not undo it, and the brief asks
only for MHWPs and patients to be disabled. A disabled user keeps their
records, their allocation and their appointments, and `auth.py` still lets them
log in. Refusing their changes is each service's own job, through
`_require_active()` in `app/services/base.py`.

## Patient service

`PatientService(repo, session, email_service=None)` in `app/services/patient.py` is restricted to
patient sessions and raises `PermissionDenied` for other roles. All methods
below are implemented. If no `email_service` is given, it creates an `EmailService`
that reads `config.json`, as `BookingService` does.

| Method                                                                              | Return value                       |
| ----------------------------------------------------------------------------------- | ---------------------------------- |
| `update_profile(first_name=None, last_name=None, email=None, emergency_email=None)` | Updated `Patient`                  |
| `mood_today()`                                                                      | Latest `MoodEntry` today or `None` |
| `log_mood(level, comment="", overwrite=False)`                                      | `MoodEntry`                        |
| `list_moods(days=30)`                                                               | List of `MoodEntry` objects        |
| `add_journal(text)`                                                                 | `JournalEntry`                     |
| `list_journals()`                                                                   | List of `JournalEntry` objects     |
| `my_mhwp()`                                                                         | Assigned `MHWP` or `None`          |
| `crisis_check(level)`                                                               | `CRISIS_TEXT` or `None`            |
| `notify_mhwp_of_crisis(entry)`                                                      | `"sent"`, `"outbox"` or `None`     |
| `notify_mhwp_of_phq9_crisis(assessment)`                                            | `"sent"`, `"outbox"` or `None`     |

`update_profile` requires an active patient, changes only provided fields, and
validates supplied names and email addresses. It persists the changes and
updates the session's patient object; it raises `NotFound` if the patient record
no longer exists. `mood_today` returns `None` when the patient has no mood entry
for today, or returns the `MoodEntry` with the greatest ID when there are
multiple entries for today.

`log_mood` requires an active patient. It accepts mood levels from 1 to 6 and
trims comments to a maximum of 500 characters. It raises `ValidationError` for
invalid values and `AlreadyExists` if a mood was already logged today and
`overwrite` is false. With `overwrite=True`, it updates that mood's existing
record; otherwise it creates a new record.

`list_moods` requires `days` to be at least 1 and returns only the patient's
moods from today and the preceding `days - 1` days, newest date and ID first.

`add_journal` requires an active patient, trims the text, rejects empty entries,
and limits text to 5,000 characters. Each call creates a new journal entry with
the current timestamp; it does not replace an earlier entry from the same day.
`list_journals` returns only the patient's entries, newest timestamp and ID
first.

`my_mhwp` reloads the patient's current allocation. It returns `None` when no
MHWP is assigned or the assigned record is missing or is not an MHWP, and raises
`NotFound` if the patient's own account no longer exists.

`crisis_check` returns `CRISIS_TEXT` from `app/utils/constants.py` for a mood
level of 2 or below, and `None` otherwise. `notify_mhwp_of_crisis` emails the
patient's MHWP the mood level and date (not the comment). It returns the
`EmailService.send` status, or `None` if no MHWP is assigned. The patient menu
calls both after a mood is saved.
For a completed PHQ-9 with question 9 answered 2, 3 or 4,
`notify_mhwp_of_phq9_crisis` emails the assigned MHWP the response and completion
time. The questionnaire menu displays `CRISIS_TEXT` and reports the delivery
status; an unavailable notification is written to the email outbox.

## Safety plan service

`SafetyService(repo, session)` in `app/services/safety.py` lets a patient view
and save their own Stanley & Brown (2012) safety plan. It raises
`PermissionDenied` for any role other than patient.

| Method             | Return value           |
| ------------------ | ---------------------- |
| `get_plan()`       | `SafetyPlan` or `None` |
| `save_plan(steps)` | Saved `SafetyPlan`     |

`steps` is a dictionary from a step key in `SAFETY_PLAN_STEPS` to a list of
item strings. Each patient has at most one plan: the first save creates it and
later saves replace its steps. `save_plan` raises `ValidationError` for an
unknown step key or an item longer than `SAFETY_ITEM_MAX_LEN`, trims spaces
and drops blank items. It calls `_require_active()`, so a disabled patient can
read their plan but not change it. Crisis contacts are in `CRISIS_TEXT` in
`app/utils/constants.py`.

## Patient CLI

`app/cli/patient_menu.py` implements the menu opened for a patient after login.
`run(s: Services)` uses `s.patient`, the `PatientService` created for that
session. Before displaying the menu, it prints up to three recommendations from
`s.resources` when available. It uses the patient's conditions and moods from
the last seven days; a mean mood level of 3 or below adds low-mood tags, while a
mean of 5 or above adds high-mood tags. If no personalized tags match, the
service falls back to general mindfulness, relaxation and breathing resources.
The recommendations are general wellbeing exercises, not medical advice or a
replacement for professional care. The menu offers:

| Menu item | Behavior |
| --------- | -------- |
| My profile | Shows the patient's contact details and assigned MHWP, if any. The patient can edit their first name, last name, email and emergency contact email; blank fields keep their current values. |
| My mood | Lets the patient log today's mood (levels 1-6, with an optional comment) or view mood history for the last 30 days. If today's mood is already logged, the menu asks before overwriting it. |
| Journal | Lets the patient write a multi-line entry or read saved entries, newest first. An empty composition cancels without saving. |
| Questionnaires | Lets the patient complete PHQ-9 or GAD-7, see the total and score band, or review their assessment history. |
| Safety plan | Lets a patient view and update their personal safety-plan steps. |
| Meditation resources | Lets a patient search the resource catalogue, review matches in a compact table (titles over 100 characters are shortened), and open a selected HTTP(S) resource in the browser. |
| Appointments | Lets a patient request an appointment using their assigned MHWP's weekly availability, view upcoming appointments and history, reschedule an upcoming appointment, or cancel one after confirmation. |
| Waiting list | Lets a patient join or leave the waiting list for their assigned MHWP. |

`0` returns from the current menu or action; from the patient menu this logs
the patient out and returns to the login prompt. `Back` from an action returns
to its menu. Service `AppError`s are displayed with `fail()` and the menu
continues. Disabled patients receive a warning, can still view their profile
and records, and are blocked from writes by the menu and the service.

## Analytics service

`AnalyticsService(repo, session)` in `app/services/analytics.py` is read-only.
`build_services` attaches it for every role, because the patient Mood trend,
the MHWP dashboard and the administrator Summary all call it. The calculations
import Pandas only when they run.

| Function | Return value |
| -------- | ------------ |
| `mood_frame(moods)` | DataFrame, date index, `level` column. An empty list gives an empty frame. |
| `weekly_mean(df)` | Series of one mean per week (`resample("W")`). Empty input gives an empty Series. |
| `rolling_mean(df, days=7)` | `float`. Mean of the last `days` calendar days, ending on the latest entry. Empty input returns `0.0`. |
| `low_streak(df, threshold=LOW_MOOD_THRESHOLD)` | `int`. Days counted back from the latest entry while each day is at or below `threshold`. A missing calendar day ends the streak. |
| `longest_low_streak(df, threshold=LOW_MOOD_THRESHOLD)` | `int`. The longest such run anywhere in the history. A gap starts a new run. |
| `trend(df, days=7)` | `"up"`, `"down"` or `"flat"`. Compares the newer half of that window with the older half. Fewer than two days is `"flat"`. |
| `risk_score(low_streak_days, mood_trend, phq9_item9, missed_appointments)` | `int`. Higher means look at this patient sooner. PHQ-9 item 9 (0–3, or `None`) is worth 8 points per step and `None` counts as 0. The current low-mood streak is worth 2 points per day, capped at 7 days. A downward trend adds 4; flat and up add 0, so an improvement cannot cancel the other points. Each past appointment the patient cancelled is worth 3, capped at 3. |
| `risk_parts(low_streak_days, mood_trend, phq9_item9, missed_appointments)` | `dict`. The same four inputs after the caps, with the points for each: `item9_points`, `streak_points`, `trend_points` and `missed_points`. Their sum is `risk_score`. |
| `format_risk_weights()` | `str`. Those weights, what each input means, and "For information only, not a diagnosis." |
| `format_trend_summary(summary)` | `str`. The 7-day average, the 30-day average, the longest low-mood streak and the trend, then "For information only, not a diagnosis." No moods yet prints "No mood entries yet." and the same disclaimer. |

`LOW_MOOD_THRESHOLD` is `2` and `LOW_STREAK_DAYS` is `3`, both in
`app/utils/constants.py`. Mood level 1 is worst and 6 is best (`MOOD_LEVELS`).

| Method | Return value |
| ------ | ------------ |
| `patient_summary(patient_id)` | One summary dictionary |
| `dashboard(mhwp_id)` | List of `patient_summary` dictionaries for patients allocated to this MHWP, highest `risk_score` first. Equal scores put the lower 7-day average first. No moods yet comes after a recorded average. The same average is ordered by name, then id. |
| `user_statistics()` | Patient, MHWP, unallocated and disabled counts |
| `allocation_statistics()` | One row per MHWP with their caseload, busiest first |
| `booking_statistics()` | One row per MHWP with their confirmed bookings and confirmation wait |
| `alerts(mhwp_id)` | List of alert strings |
| `email_alerts(mhwp_id)` | List of short notes for emails just sent or saved |
| `patient_moods(patient_id)` | That patient's `MoodEntry` objects, oldest first |
| `get_patient(patient_id)` | `Patient`. `NotFound` when the id is missing or is not a patient |
| `chart_dir()` | `Path` of `data/exports` |

`patient_summary` keys are `patient_id`, `name`, `last_mood`, `avg7`, `avg30`,
`low_streak`, `longest_streak`, `trend`, `next_appointment`, `phq9_item9`,
`missed_appointments` and `risk_score`. `last_mood` is a `MoodEntry` or
`None`. `avg7` and `avg30` are `None` when the patient has no moods; otherwise
they are floats. `low_streak` is the current run and `longest_streak` is the
longest run. `trend` is `"up"`, `"down"` or `"flat"`. `next_appointment` is
the earliest future appointment dictionary that is not cancelled, or `None`.
`phq9_item9` is answer 9 on the latest saved PHQ-9, or `None`. A later GAD-7
does not supply it. `missed_appointments` counts cancelled appointments whose
start is already past and whose `cancelled_by` is the patient. A practitioner
cancellation, a future cancellation, and a past confirmed appointment are not
counted. `risk_score` is `risk_score()` of the streak, trend, item 9 and
missed count.

`user_statistics` keys are `patients`, `mhwps`, `unallocated` and `disabled`.

`allocation_statistics` items are `name`, `patients`, `disabled` and
`overload_factor`, busiest caseload first. `overload_factor` is the MHWP's
caseload divided by the mean, or `None` when no MHWP is active. The mean covers
only MHWPs who are not disabled, so a disabled colleague neither lowers the bar
nor is measured against it. Disabled MHWPs are still listed, so patients left
behind an account can be reallocated, but are never flagged as overloaded.
`CASELOAD_OVERLOAD_FACTOR` in `app/utils/constants.py` is the factor at which
the menu flags a row.

`booking_statistics` items are `name`, `confirmed_this_week`,
`confirmed_all_time` and `confirmed_within_a_day`. Only appointments with status
`CONFIRMED` are counted, and `confirmed_this_week` needs a start in the current
Monday-to-Sunday week. `confirmed_within_a_day` is the share of those confirmed
within 24 hours of being requested, or `None` when no appointment carries both
timestamps: a record saved before the timestamps existed is left out of that
share rather than counted as an instant confirmation.

The administrator menu's *Service statistics* submenu prints these three.

`alerts` includes a patient only when `low_streak` is at least
`LOW_STREAK_DAYS`. Each string names the patient and the streak and says the
alert is for information only, not a diagnosis. `email_alerts` sends the same
cases through `EmailService.send`. The subject is
`TherapyLink low-mood alert: {name} ({latest mood date})`. If `email_log`
already has that recipient and subject, nothing is sent. The return value is
one note per email just sent or saved to the outbox. An `AppError` from
`send` becomes a "Could not email" note and does not stop the other patients.
The MHWP menu calls both methods when it opens, prints each alert with `warn`
and each note with `info`, then shows the menu. If the logged-in MHWP is
disabled, it warns that the account cannot make changes; read access remains
available while service-level checks refuse writes.

The MHWP menu's Dashboard option prints `format_risk_weights()`, then a
`Ranked order` list. The order is:

1. Higher `risk_score` first.
2. The same score: lower 7-day average first. Level 1 is the worst mood and level 6 is the best.
3. No moods yet, so `avg7` is `None`, comes after a patient who has an average.
4. The same average: name, then id.

Each entry is numbered and shows that patient's score, the four weighted parts
(`mood streak`, `mood trend`, `PHQ-9 item 9`, `missed`) and the sum of those
parts. It also shows the latest mood, the 7-day average and the next
appointment, then `format_trend_summary` for each patient. Choosing a patient
prints `text_bar_chart` for 14 days and writes the HTML chart. Choice 1 is the
patient at the top of that order.

## Charts

`app/cli/charts.py` draws mood charts. Both functions take `MoodEntry` objects.

| Function | Return value |
| -------- | ------------ |
| `text_bar_chart(moods, days=14)` | `str`. One line per day in the last `days` calendar days, ending on the latest entry: date, a `#` bar of length `level * 2`, and the level name. No entries returns `"No mood entries."` |
| `write_html_chart(patient, moods, out_dir)` | `Path` of `{username}_mood.html` written under `out_dir`. The page is an inline SVG using the colours in `MOOD_LEVELS`, and it says the chart is for information only, not a diagnosis. The folder is created if needed. |

## Resource service

`ResourceService` in `app/services/resources.py` is a read-only service that
does not require a session.

| Method                             | Return value                   |
| ---------------------------------- | ------------------------------ |
| `ResourceService(catalog_path)`    | Initialised service            |
| `search(keyword)`                  | Matching `Resource` objects    |
| `open(resource)`                   | `None`                         |
| `recommend(patient, recent_moods)` | Recommended `Resource` objects |

The catalogue path points to the resource JSON catalogue
(`resources/meditations.json`). Search splits the keyword into words, matches
them against resource titles, tags and descriptions, and ranks resources with
more matches higher. Search text is split into unique, lower-case words.
Words match at the start of catalogue words, so `breath` matches `breathing`
but `thing` does not match as a fragment of `breathing`. If any resources match
every query word, only those full matches are returned. Otherwise, matching
resources are ranked first by the number of query words matched, then by match
points, title and ID. Empty, punctuation-only and non-string searches raise
`ValidationError`. Catalogue read/JSON errors raise `DataFileError`.
`open(resource)` accepts HTTP(S) URLs and opens them in the default browser;
invalid URLs raise `ValidationError`, and a failed browser launch raises
`AppError` with the URL for manual copying.
The patient menu exposes search as `Meditation resources`. It searches for
matches, shows the best ten, asks the patient to choose a result, and confirms
before opening the browser. Catalogue failures are handled at service startup
so login can continue; when the catalogue is unavailable, the patient menu
still opens without recommendations.

`recommend(patient, recent_moods)` returns up to three resources. It adds
lower-case patient-condition tags to the wanted tags, then adds `low mood` and
`depression` when the supplied mood average is 3 or below, or `high mood` and
`happiness` when it is 5 or above. Resources are ranked by the number of exact
tag matches, with title and ID as deterministic tie-breakers. If no personalized
tags match, it ranks resources tagged `mindfulness`, `relaxation`, `breathing`
or `guided meditation` instead. It returns an empty list if no resource matches
either personalized or general tags.

## Questionnaires

`load_questionnaires() -> QuestionnaireSet` loads the questionnaire
definitions from `resources/questionnaires.json` and validates question counts,
answer choices, and complete score-band coverage. `score(kind, answers) ->
tuple[int, str]` validates and sums zero-based answers and returns a total and
score band. `AssessmentService.take(kind, answers) -> Assessment` saves a
patient's assessment. `history(patient_id, kind=None) -> list[Assessment]`
returns newest-first history; patients can only access their own history, and
MHWPs can access only their assigned patients' history. The patient CLI displays
the configured informational disclaimer and lets a patient complete either
questionnaire or review past results. Disabled patients can review past results
but are stopped before starting PHQ-9 or GAD-7. During completion, answer 0 goes
back to the previous question (and cancels from the first question), allowing
the patient to review and change an earlier response before submission. The MHWP
record includes the same history.

## Authentication

`Session(user)` holds the logged-in user in `session.user`.
`AuthService(repo).login(username, password)` returns a `Session` or raises
`AuthError` for invalid credentials, matching the menu and base service interfaces.
`AuthService(repo).register(user)` saves a new `Patient` or `MHWP` with a unique
email address and the next username in its role (`patient9`, `mhwp4`, ...).
Usernames from deleted accounts are skipped. Registration keeps the password set
on `user` (empty if none was typed) and returns it with its ID. Any other role
raises `PermissionDenied`.

## Application loop

`run(repo)` in `app/cli/app.py` is the application loop. `main()` prepares the
data folder and the demo users and then calls it, so `main.py` holds no menu
code. The loop asks for a login, opens the menu for that user's role, and
returns to the login prompt when the menu is left, so a second user can sign in
without restarting. `q` at the username prompt ends the program, and `r` opens
`register_screen(auth)`, which asks for the new account's details and returns
to the login prompt. Patients can select conditions or press Enter to skip.

`login_screen(auth)` repeats the login prompt until it has a `Session` and
returns `None` when the user types `q`. It catches `AppError`, not `AuthError`
alone, because a damaged saved record raises `DataFileError` while the user is
being looked up; the message is printed and the prompt repeats.

`Services` bundles the services a menu may use, one attribute per role, holding
`None` for a role the logged-in user does not have.
`build_services(repo, session)` constructs only the services that user's role
allows, so each service constructor's `PermissionDenied` check runs once, at
login, rather than on every action. `admin` receives `AdminService`, `mhwp`
receives `MHWPService`, and `patient` receives `PatientService`,
`AssessmentService`, `SafetyService`, `BookingService` and the resource
service when its catalogue loads successfully. Every role also receives
`AnalyticsService`, so the
patient Mood trend uses the same calculations as the MHWP dashboard and the
administrator Summary; `AnalyticsService` is the one service that does not
check the role. `ROLE_MENUS` maps `admin`, `mhwp` and `patient` to their CLI
menus; a role with no entry is told its menu is not available yet.

The dispatcher passes the session and the `Services` bundle to the selected
menu. The admin and patient menus expose `run(s: Services)`; the MHWP menu
exposes `run(session, s)`. Menus read the logged-in user from a service they
already hold (for example, `s.patient.user`, since `BaseService` stores the
session) and never construct services or repeat a permission check themselves.

## Validation

`app/utils/validators.py` holds the shared input validators. Each one returns
the cleaned value and raises `ValidationError` with a message written for the
person at the terminal, so a menu can print `str(error)` without rewording it.

| Function                        | Returns     | Cleaning applied                       |
| ------------------------------- | ----------- | -------------------------------------- |
| `validate_name(value)`          | `str`       | Trims surrounding whitespace           |
| `validate_email(value)`         | `str`       | Trims and lowercases                   |
| `validate_mood_level(value)`    | `int`       | Accepts an `int` or the typed text     |
| `validate_conditions(names)`    | `list[str]` | Trims, de-duplicates, canonical casing |
| `validate_text(value, max_len)` | `str`       | Trims before measuring the length      |
| `validate_int(value, lo, hi)`   | `int`       | Accepts an `int` or the typed text     |
| `validate_date(value)`          | `date`      | Trims surrounding whitespace           |

`validate_name` accepts letters, spaces, apostrophes and hyphens, and requires
at least one letter. `validate_email` requires a single `@`, an ASCII local
part of 1 to 64 characters whose dots are single and neither leading nor
trailing, and a dotted domain; the whole address may not exceed 320 characters.
`validate_mood_level` accepts only the keys of `MOOD_LEVELS` in
`app/utils/constants.py`. `validate_conditions` matches each name against
`CONDITIONS` in the same file, ignoring case, and returns the casing used
there, so a saved condition is always spelled the same way.
`validate_int` checks a whole number against an optional `lo` and `hi`; both
bounds are inclusive and either may be omitted.
`validate_date` reads a `YYYY-MM-DD` date and refuses a date that does not
exist, such as `2026-02-30`.

Empty input raises `ValidationError` in every validator except
`validate_text`, which returns `""`, and `validate_conditions`, which returns
an empty list because a patient may have no recorded conditions. A caller that
lets a field be left blank therefore skips validation itself instead of relying
on the validator.

## Prompts

`app/cli/prompts.py` collects input and prints output for every menu. Prompt
text is the caller's, so a prompt that accepts `0` to go back, or allows a blank
answer, says so in the string it passes.

`ask(prompt, validator=None, optional=False)` is the base. It trims the answer,
repeats the prompt while the answer is blank, returns `None` instead when
`optional` is set, and raises `Back` if the answer is `0`. A `ValidationError`
from the validator is printed and the prompt repeats, so a prompt never returns
a value the validator rejected. `ask_name`, `ask_text`, `ask_email`,
`ask_conditions`, `ask_specialisation`, `ask_int` and `ask_date` wrap it with
the matching validator; `ask_text` defaults to a maximum of 200 characters, and
`ask_int` requires both bounds.

| Function                               | Returns     | Notes                                    |
| -------------------------------------- | ----------- | ---------------------------------------- |
| `ask_name(prompt, optional)`           | `str`       | Letters, spaces, apostrophes and hyphens |
| `ask_text(prompt, optional, max_len)`  | `str`       | `max_len` defaults to 200                |
| `ask_email(prompt, optional)`          | `str`       |                                          |
| `ask_conditions(prompt, optional)`     | `list[str]` | Condition names; `(none)` returns `[]`   |
| `ask_specialisation(prompt, optional)` | `str`       | Capped at `MAX_LEN_SPECIALISATION`       |
| `ask_int(prompt, lo, hi, optional)`    | `int`       | Both bounds required and inclusive. `0` is returned when it is inside the bounds, and raises `Back` when it is not. |
| `ask_choice(prompt, options)`          | `int`       | One index into `options`                 |
| `ask_multi_choice(prompt, options)`    | `list[int]` | Indices, de-duplicated and sorted        |
| `ask_yes_no(prompt, default)`          | `bool`      | A blank answer returns `default`         |
| `ask_multiline(prompt)`                | `str`       | Lines joined with `\n`                   |
| `ask_date(prompt, optional)`           | `date`      | A `YYYY-MM-DD` date                      |

`ask_name`, `ask_text`, `ask_email`, `ask_conditions`, `ask_specialisation`,
`ask_int` and `ask_date` return `None` when `optional` is set and the field is left blank, which is how a
caller allows an empty value instead of relying on the validators. A menu that
edits an existing record therefore reads `None` as "keep the current value".

`ask_specialisation` is `ask_text` fixed to `MAX_LEN_SPECIALISATION` in
`app/utils/constants.py`, the same constant `AdminService` validates against,
so a too-long entry is refused at the prompt and re-asked instead of reaching
the service and losing the other fields already answered.

`ask_conditions` prints `CONDITIONS` followed by a final `(none)` option and
returns the chosen names, not indices, so the result can go straight to a
service. Choosing `(none)` returns an empty list, which is how a patient's
conditions are cleared; choosing it together with a condition raises
`ValidationError` and the prompt repeats.

`ask_choice` and `ask_multi_choice` print the options numbered from 1 and
return 0-based indices, so `options[result]` is the choice. `ask_multi_choice`
accepts the numbers separated by commas, spaces or both. Both raise `Back` when
`options` is empty. Typing `0` also raises `Back`, because the printed numbers
start at 1. `ask_yes_no` accepts `y`, `yes`, `n` and `no` in any case, and `0`
goes back. `ask_multiline` reads one line at a time until a blank line and raises `Back`
if nothing was entered. `ask_date` returns a `date`, not a string, so a caller
that saves it converts it with the helpers below.

`show_table(headers, rows)` pads every column to its widest value, counting the
header, renders `None` as a blank cell, and prints a message instead of an
empty table when there are no rows. `print_menu(title, options)` prints the
title and then each key of `options` as the number shown to the user, so the
menu chooses its own numbering. Numbered action menus use
`menu_loop(title, actions, *args, before=None)`. `actions` maps menu numbers
to `(label, handler)` pairs; the selected handler is called with `*args`.
Selecting `0` leaves the menu, while `Back` from a handler redisplays it.
An `AppError` from a handler is shown with `fail()` and the menu continues.
The optional `before` callback runs before each menu display; an `AppError`
from it is shown and closes the menu. The records menu uses this callback to
reload and display the selected patient's record before every choice. `ok`,
`info`, `warn` and `fail` print a message
behind `[ok]`, `[i]`, `[!]` and `[x]`.

Prompt helpers and handlers raise `Back` to abandon the current action;
`menu_loop` catches it and shows the menu again. Numbered action menus across
the CLI use this shared helper; `app/cli/admin_menu.py` shows the pattern.

## Dates

`app/utils/dates.py` converts between the stored strings and `date` or
`datetime` objects. Records hold the strings; services and menus work with the
objects, so a value is converted once on the way in and once on the way out.

| Function               | Returns    | Format                  |
| ---------------------- | ---------- | ----------------------- |
| `today_str()`          | `str`      | `DATE_FMT`, today       |
| `now_str()`            | `str`      | `DATETIME_FMT`, now     |
| `date_from_str(s)`     | `date`     | Reads `DATE_FMT`        |
| `datetime_from_str(s)` | `datetime` | Reads `DATETIME_FMT`    |
| `datetime_to_str(dt)`  | `str`      | Writes `DATETIME_FMT`   |
| `week_start(d)`        | `date`     | The Monday of that week |
| `human(dt)`            | `str`      | `Sat 21 Nov 2026 14:30` |

`date_from_str` and `datetime_from_str` raise `ValueError` for anything they
cannot read, which `validate_date` turns into a `ValidationError` for the
prompts. `week_start` is the Monday the admin summary counts a week from, so a
week runs Monday to Sunday. `human` is for display only; never save its output.

## Errors and startup

`app/utils/errors.py` declares the shared `AppError` subclasses, including
`ValidationError`, `PermissionDenied`, `NotFound` and `AuthError`.

`create_demo_data(repo)` populates demo users with empty passwords, then
`seed_moods(repo)` stores 30 consecutive daily moods, ending today, for
`patient1` to `patient7`. `patient1` (Alice Smith) ends on three days at level
2 so the low-mood alert has a case to show. `patient8` has no moods. `main()`
initialises the data folder and creates this demo data on the first run.
`--reset` requires `y` or `yes` before clearing all collections, including
assessments, and restoring the demo users and their mood history.

Normal startup hands over to `run(repo)` in `app/cli/app.py`; see
_Application loop_ above.

## Types and date formats

Function signatures specify input and return types. IDs are integers; unsaved IDs
and optional allocations use `int | None`. `None` is also returned for missing
records. Mood dates use `YYYY-MM-DD` strings. Appointment start/end and journal
timestamps use `YYYY-MM-DDTHH:MM` strings, matching `DATETIME_FMT` in
`app/utils/constants.py`.
