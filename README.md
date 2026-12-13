# TherapyLink

A mental health management system for Group 1's coursework in COMP0066.

*Parts of this README have been written with the assistance of AI to improve readability and consistency.*

## Requirements

- Python 3.10 or newer. The type hints use the `X | None` syntax, which earlier versions cannot parse.
- Pandas, for the mood averages, weekly means and trend. It is imported only when those statistics are calculated. NumPy is not used directly; it is installed as a dependency of Pandas.

Nothing else is required. There are no web frameworks, no database and no configuration file to edit.

## Virtual environment (optional)

From the project folder, on macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows (Command Prompt):

```bat
py -m venv .venv
.venv\Scripts\activate.bat
```

Run `deactivate` when finished. Activate the environment again when opening a new terminal.

## Install dependencies (if needed)

```bash
python3 -m pip install numpy pandas
```

## Run

From the project folder:

```bash
python3 main.py
```

Use `python` if that is the Python command on your machine. The first run creates the `data/` folder and fills it with the demo data automatically: twelve accounts, thirty days of mood history for each allocated patient, journal entries and a calendar of appointments. Nothing needs importing or configuring first.

## Demo accounts

| Role          | Usernames                 |
| ------------- | ------------------------- |
| Administrator | `admin`                   |
| MHWP          | `mhwp1` to `mhwp3`        |
| Patient       | `patient1` to `patient8`  |

All passwords are empty: press Enter at the password prompt. Type `r` at the username prompt to register a new patient or MHWP account, `q` to quit, or press `Ctrl+C` to exit.

Allocated demo patients `patient1` to `patient7` start with 30 days of mood entries. `patient8` has none. Alice Smith (`patient1`) ends on nine Low days and three Bad days, a 12-day low-mood streak, so Ben Jones (`mhwp1`) sees a low-mood alert at login.

## Appointment email setup

The booking service emails the MHWP when a patient requests an appointment. It emails both parties when an appointment is confirmed, cancelled, or rescheduled. To enable SMTP:

1. Copy `config.example.json` to `config.json` in the project folder.
2. Set `host` to `smtp.gmail.com`, `port` to `587`, `username` and `from_email` to the group email address, and `password` to that account's app password. Generate an app password in the Google Account's Security settings under **App passwords**; Google may require 2-Step Verification. Use this instead of the account's normal password.
3. Keep `config.json` private. It is ignored by Git; do not commit it or include it in the coursework ZIP.

To test the SMTP settings without making an appointment, run `python3 main.py --test-email your-address@example.com`. This sends a real test message if SMTP is configured and records the attempt in `data/email_log.json`. It does not change an appointment. If the message is only saved to `outbox/`, it was not delivered.

The application uses SMTP with STARTTLS. If `config.json` is absent, its SMTP credential fields are all blank (as in the untouched template), or SMTP delivery fails, it writes `.eml` files to `outbox/` and records the delivery status in `data/email_log.json`. Incomplete or invalid settings are reported as errors instead of silently treated as a successful send or saved to the outbox. An outbox file is saved, not delivered; open it and send it manually if needed. The outbox and email log may contain recipients' email addresses and are excluded from Git. The booking service is integrated into both the patient and MHWP menus, with email notifications triggered automatically by the relevant appointment actions.

## Functionality

TherapyLink is a command-line application with three roles — administrator, mental health and wellbeing practitioner (MHWP), and patient. After a successful login it shows the user's name and role and opens the menu for that role. Logging out returns to the login prompt, so another user can sign in without restarting. All records are stored as JSON under `data/` and persist between runs.

Numbered menus share the loop in `app/cli/prompts.py`: after an action, or after going back, the menu is shown again, and `0` leaves it. Input is validated at the prompt, so invalid entries are rejected with a message and asked for again rather than accepted or crashing. An application error raised by an action is displayed and the menu continues.

New patients and MHWPs can also register from the login prompt. Account email addresses must be unique. Usernames advance for each role (e.g. `patient9`), skipping usernames from deleted accounts. Users can set a password or press Enter for none, and patients can select conditions or skip that question.

### Administrator

The administrator can allocate patients to MHWPs, edit patient and MHWP details, disable and re-enable accounts, delete accounts, and open the service statistics and the audit log. Every menu that asks the administrator to pick a user lists patients and MHWPs together in surname order, with each person's username and role beside their name. Reallocating a patient cancels their upcoming appointments with their previous MHWP, so the menu warns about this and asks for confirmation first.

A disabled account stays in the system and can still log in and log out, but every change is refused. This is enforced in the service layer rather than in the menus, so it applies to every feature. Administrator accounts cannot be disabled.

### Patient

The patient menu provides profile, mood, journal, questionnaire, meditation-resource, appointment and waiting-list features, and recommends up to three exercises when it opens. Patients edit their own name, email and emergency contact email; record a mood for the day on the six-point colour scale with a comment; and write journal entries, each saved with the date and time.

The resource service loads `resources/meditations.json`, ranks catalogue entries by keyword, and opens valid HTTP(S) resource links. Searches match word prefixes in titles, tags and descriptions. If any resources match every query word, only those full matches are returned. Otherwise, fallback results are ordered by number of query words matched, then match points. When the patient menu opens, up to three exercises are recommended using the patient's conditions and the average of their moods from the last seven days. A low average (3 or below) adds low-mood tags; a high average (5 or above) adds high-mood tags. If no personalised tags match, the service recommends broadly applicable mindfulness, relaxation or breathing resources instead. These suggestions are general wellbeing exercises, not medical advice or a replacement for professional care. Search-result tables shorten titles longer than 100 characters while preserving the full title when a resource is selected.

### MHWP

The MHWP menu provides the dashboard, the patient-record workflow, the calendar view and appointment management. Practitioners can view assigned patients' conditions, notes, recent moods and questionnaire history; set conditions from the predefined list; and append dated, attributed notes. Access controls restrict records to assigned patients, and disabled MHWPs can view records but cannot change them. The record view is refreshed before each menu prompt; an error during that refresh is displayed and closes the record menu.

### Appointments

Patients view their assigned MHWP's availability through a text-based weekly calendar, request appointments, and reschedule or cancel existing bookings. MHWPs navigate the same weekly calendar, see requested and confirmed appointments, and confirm or cancel them. The booking service validates requests, prevents conflicting bookings and manages status changes. Email notifications go to both parties when an appointment is confirmed, cancelled or rescheduled, and to the MHWP when a patient first requests one. Appointment data is stored in `data/appointments.json`.

## PHQ-9 and GAD-7 questionnaires

Patients can complete the PHQ-9 and GAD-7 questionnaires from the patient menu, receive a summed score and severity band, and review their past results. The assigned MHWP can view a patient's questionnaire history in that patient's record. Questionnaire definitions and scoring bands are stored in `resources/questionnaires.json`. Results are informational and are not a diagnosis.

Reliable change compares the earliest and latest saved scores for each questionnaire. A decrease of at least 6 points on the PHQ-9 or 4 points on the GAD-7 is reported as reliable improvement; an increase of the same size is reliable deterioration. Smaller changes are reported as no reliable change. At least two scores of the same questionnaire are needed. These reliable change indices come from Table 9 (page 55) of the [NHS Talking Therapies for anxiety and depression manual, version 8](https://www.england.nhs.uk/publication/the-improving-access-to-psychological-therapies-manual/). Because the app does not track treatment episodes, it compares all saved scores rather than scores within a specific course of treatment.

The administrator's Summary lists the number of patients and MHWPs, unallocated patients, disabled users, and confirmed bookings for each MHWP in the current week (Monday to Sunday). The MHWP dashboard ranks that practitioner's patients by a risk score, highest first, and prints the weights above a numbered list. When two scores are equal, the lower 7-day average comes first: level 1 is the worst mood and level 6 is the best, so a lower average is seen sooner. A patient with no moods yet comes after anyone who has an average. The same average is ordered by name. Each entry shows the score and the points from each weight: mood streak, mood trend and PHQ-9 item 9, then their sum. Item 9 is the latest PHQ-9 answer, from 0 to 3; no PHQ-9 yet counts as 0. An upward or flat trend adds nothing. The score is PHQ-9 item 9 × 8, plus the current low-mood streak × 2 (at most 7 days), plus 4 when the 7-day mood trend is down. A low mood is level 3 (Low) or below. Missed appointments are not part of the score. Each entry also shows the latest mood, 7-day average and next appointment. Under that list, and from the patient's My mood menu (Mood trend), both see the 7-day average, the 30-day average, the longest low-mood streak, and whether the recent trend is up, down or flat. Choosing a patient on the dashboard also prints a 14-day text chart and writes an HTML chart under `data/exports/`. Every one of these screens says the figures are for information only, not a diagnosis.

## Audit log

Sign in as an administrator and select **Audit log** to view saved changes, most recent first. Each entry shows the local time, the account responsible, and what changed. Demo data creation is excluded from the log.

Account deletions appear as one line with a count of related changes. The audit file keeps each underlying entry.

The log is stored in `data/audit_log.json`. Descriptions include account names and the fields changed where relevant. They omit values such as passwords, email addresses, journal text and questionnaire answers.

## Appointment waiting list

Patients can choose **Waiting list** from the patient menu to join or leave the list for their assigned MHWP. When a cancellation or reschedule frees a future slot, the app offers it by email to the first eligible patient in the order they joined.

The patient can request the time through the usual booking flow and can rejoin the waiting list after receiving an offer. When SMTP is unavailable, the offer is saved to `outbox/` for manual delivery.

## Reset demo data

```bash
python3 main.py --reset
```

This asks for confirmation before deleting saved data and restoring the demo users and their mood history. Enter `y` or `yes` to continue. Any other answer cancels. A confirmed reset clears all saved collections, including assessments and the audit history. The audit log starts empty after the reset.

The restored demo data covers the twelve demo users, thirty days of mood history and three journal entries for each allocated patient, and a spread of confirmed and cancelled appointments across the current week, with pending appointment requests in the week that follows so that they are always still to come. Behind the current week sit `HISTORY_WEEKS` weeks of standing weekly appointments, all confirmed, so the booking statistics have an all-time figure to compare this week against. Every appointment records when it was requested and when it was confirmed or cancelled, with the gaps mixed either side of 24 hours so the confirmation share is a real percentage. `patient8` is deliberately left unallocated with no records of their own. Appointments and journal entries are anchored to the current date rather than to fixed dates, so the demo data does not go stale.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

The tests use separate data folders and do not modify the application's `data/`.
