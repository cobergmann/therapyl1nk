# TherapyLink

A mental health management system for Group 1's coursework in COMP0066.

## Requirements

- Python 3.10 or newer (the type hints use the `X | None` syntax)
- NumPy and Pandas, used for the mood averages, weekly means and trend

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
python -m pip install numpy pandas
```

## Run

From the project folder:

```bash
python main.py
```

Use `python3` if that is the Python command on your machine. The first run creates the `data/` folder and demo users automatically.

## Demo accounts

| Role          | Usernames                 |
| ------------- | ------------------------- |
| Administrator | `admin`                   |
| MHWP          | `mhwp1`, `mhwp2`, `mhwp3` |
| Patient       | `patient1` to `patient8`  |

All passwords are empty: press Enter at the password prompt. Type `r` at the username prompt to register a new patient or MHWP account, `q` to quit, or press `Ctrl+C` to exit.

Allocated demo patients `patient1` to `patient7` start with 30 days of mood entries. `patient8` has none. Alice Smith (`patient1`) ends on three low-mood days, so Ben Jones (`mhwp1`) sees a low-mood alert at login.

## Appointment email setup

The booking service emails the MHWP when a patient requests an appointment. It emails
both parties when an appointment is confirmed, cancelled, or rescheduled. To enable SMTP:

1. Copy `config.example.json` to `config.json` in the project folder.
2. Set `host` to `smtp.gmail.com`, `port` to `587`, `username` and `from_email`
   to the group email address, and `password` to that account's app password.
   Generate an app password in the Google Account's Security settings under
   **App passwords**; Google may require 2-Step Verification. Use this instead
   of the account's normal password.
3. Keep `config.json` private. It is ignored by Git; do not commit it or include
   it in the coursework ZIP.

To test the SMTP settings without making an appointment, run
`python3 main.py --test-email your-address@example.com`. This sends a real test
message if SMTP is configured and records the attempt in
`data/email_log.json`. It does not change an appointment. If the message is
only saved to `outbox/`, it was not delivered.

The application uses SMTP with STARTTLS. If `config.json` is absent, its SMTP
credential fields are all blank (as in the untouched template), or SMTP delivery
fails, it writes `.eml` files to `outbox/` and records the delivery status in
`data/email_log.json`. Incomplete or invalid settings are reported as errors
instead of silently treated as a successful send or saved to the outbox. An
outbox file is saved, not delivered; open it and send it manually if needed.
The outbox and email log may contain recipients' email addresses and are
excluded from Git. The booking service is integrated into both the patient and MHWP menus, with email notifications triggered automatically by the relevant appointment actions.

## Current functionality

Models, JSON storage, demo data, authentication and user deletion with related record cleanup are implemented. The shared input validators, the date helpers and the CLI prompt helpers are implemented and unit tested. Data is saved in `data/` and persists between runs.


The application loop lives in `app/cli/app.py`. After a successful login it shows the user's name and role and opens the menu for their role. 
The administrator's menu can allocate patients to MHWPs, edit patient and MHWP details, change enabled status, delete accounts, and open the service statistics. Every menu that asks the administrator to pick a user lists patients and MHWPs together in surname order, with each person's username and role beside their name. Reallocating a patient cancels their upcoming appointments with their previous MHWP, so the menu warns about this and asks for confirmation first. 
The patient menu provides profile, mood, journal, questionnaire, meditation-resource, appointment and waiting-list features. It also recommends up to three exercises when it opens.
The MHWP menu provides the dashboard, patient-record workflow, calendar view and appointment management features. Logging out returns to the login prompt, so another user can sign in without restarting.
Numbered action menus share the loop in `app/cli/prompts.py`: after an action or going back, the menu is shown again; `0` leaves it. Application errors from an action are displayed and the menu continues. The MHWP patient-record view is refreshed before each menu prompt; an error during that refresh is displayed and closes the record menu.
The booking service is fully integrated into the patient and MHWP menus. Patients can view their assigned MHWP's availability through a text-based weekly calendar, request appointments and manage existing bookings. 
MHWPs can navigate their weekly calendar, view requested and confirmed appointments, and confirm or cancel bookings. 
The booking service validates appointment requests, prevents conflicting bookings and manages appointment status changes. Email notifications are generated for both parties when appointments are confirmed, cancelled or rescheduled. 
Appointment data is stored in `data/appointments.json` and persists across sessions.

New patients and MHWPs can register from the login prompt. Account email addresses must be unique. Usernames advance for each role (e.g. `patient9`), skipping usernames from deleted accounts. Users can set a password or press Enter for none. Patients can select conditions or skip that question.

The MHWP patient-record workflow is available from the MHWP menu. Practitioners can view assigned patients' conditions, notes, recent moods and questionnaire history; set conditions from the predefined list; and append dated, attributed notes. Access controls restrict records to assigned patients, and disabled MHWPs can view records but cannot change them.

The resource service loads `resources/meditations.json`, ranks catalogue entries
by keyword, and opens valid HTTP(S) resource links. Searches match word prefixes
in titles, tags and descriptions. If any resources match every query word, only
those full matches are returned. Otherwise, fallback results are ordered by
number of query words matched, then match points. Patients can search and select
resources from the patient menu. When that menu opens, up to three exercises
are recommended using the patient's conditions and the average of their moods
from the last seven days. A low average (3 or below) adds low-mood tags; a high
average (5 or above) adds high-mood tags. If no personalized tags match, the
service recommends broadly applicable mindfulness, relaxation or breathing
resources instead. These suggestions are general wellbeing exercises, not
medical advice or a replacement for professional care. Search-result tables
shorten titles longer than 100 characters while preserving the full title
when a resource is selected.

## PHQ-9 and GAD-7 questionnaires

Patients can complete the PHQ-9 and GAD-7 questionnaires from the patient
menu, receive a summed score and severity band, and review their past results.
The assigned MHWP can view a patient's questionnaire history in that patient's
record. Questionnaire definitions and scoring bands are stored in
`resources/questionnaires.json`. Results are informational and are not a
diagnosis.

Reliable change compares the earliest and latest saved scores for each
questionnaire. A decrease of at least 6 points on the PHQ-9 or 4 points on the
GAD-7 is reported as reliable improvement; an increase of the same size is
reliable deterioration. Smaller changes are reported as no reliable change.
At least two scores of the same questionnaire are needed. These reliable change
indices come from Table 9 (page 55) of the
[NHS Talking Therapies for anxiety and depression manual, version 8](https://www.england.nhs.uk/publication/the-improving-access-to-psychological-therapies-manual/).
Because the app does not track treatment episodes, it compares all saved scores
rather than scores within a specific course of treatment.

The administrator's Summary lists the number of patients and MHWPs, unallocated patients, disabled users, and confirmed bookings for each MHWP in the current week (Monday to Sunday). The MHWP dashboard ranks that practitioner's patients by a risk score, highest first, and prints the weights above a numbered list. When two scores are equal, the lower 7-day average comes first: level 1 is the worst mood and level 6 is the best, so a lower average is seen sooner. A patient with no moods yet comes after anyone who has an average. The same average is ordered by name. Each entry shows the score and the points from each weight: mood streak, mood trend, PHQ-9 item 9 and missed appointments, then their sum. Item 9 is the latest PHQ-9 answer, from 0 to 3; no PHQ-9 yet counts as 0. A missed appointment is a past booking the patient cancelled. An upward or flat trend adds nothing. The score is PHQ-9 item 9 × 8, plus the current low-mood streak × 2 (at most 7 days), plus 4 when the 7-day mood trend is down, plus missed appointments × 3 (at most 3). Each entry also shows the latest mood, 7-day average and next appointment. Under that list, and from the patient's My mood menu (Mood trend), both see the 7-day average, the 30-day average, the longest low-mood streak, and whether the recent trend is up, down or flat. Choosing a patient on the dashboard also prints a 14-day text chart and writes an HTML chart under `data/exports/`. Every one of these screens says the figures are for information only, not a diagnosis.

## Audit log

Sign in as an administrator and select **Audit log** to view saved changes, most recent first. Each entry shows the local time, the account responsible, and what changed. Demo data creation is excluded from the log.

Account deletions appear as one line with a count of related changes. The audit file keeps each underlying entry.

The log is stored in `data/audit_log.json`. Descriptions include account names and the fields changed where relevant. They omit values such as passwords, email addresses, journal text and questionnaire answers.

## Appointment waiting list

Patients can choose **Waiting list** from the patient menu to join or leave the list for their assigned MHWP. When a cancellation or reschedule frees a future slot, the app offers it by email to the first eligible patient in the order they joined.

The patient can request the time through the usual booking flow and can rejoin the waiting list after receiving an offer. When SMTP is unavailable, the offer is saved to `outbox/` for manual delivery.

## Reset demo data

```bash
python main.py --reset
```

This asks for confirmation before deleting saved data and restoring the demo users and their mood history. Enter `y` or `yes` to continue. Any other answer cancels. A confirmed reset clears all saved collections, including assessments and the audit history. The audit log starts empty after the reset.

The restored demo data covers the twelve demo users, thirty days of mood history and three journal entries for each allocated patient, and a spread of confirmed and cancelled appointments across the current week, with pending appointment requests in the week that follows so that they are always still to come. Behind the current week sit `HISTORY_WEEKS` weeks of standing weekly appointments, all confirmed, so the booking statistics have an all-time figure to compare this week against. Every appointment records when it was requested and when it was confirmed or cancelled, with the gaps mixed either side of 24 hours so the confirmation share is a real percentage. `patient8` is deliberately left unallocated with no records of their own. Appointments and journal entries are anchored to the current date rather than to fixed dates, so the demo data does not go stale.

## Tests

```bash
python -m unittest discover -s tests -t .
```

The tests use separate data folders and do not modify the application's `data/`.

## Coursework requirements and implementation

Checked items are implemented; partially implemented features remain unchecked.

### Features

- [x] All user types should be able to login/logout using a username and password pair (see note 1 below).

  <sub>**Code:** [`app/services/auth.py`](app/services/auth.py), [`app/cli/app.py`](app/cli/app.py).</sub>

#### (a) The admin

- [x] **a.** Allocates registered patients to registered MHWPs. One MHWP per patient.

  <sub>**Plan:** A patient has exactly one MHWP; reallocating warns that it cannot be undone and asks for confirmation; unallocated patients are listed separately in the summary. Reallocating cancels the patient's requested and confirmed appointments that are still to come with their previous MHWP, which emails both of them and offers each freed slot to that MHWP's waiting list. Appointments in the past and appointments that were already cancelled are left as they are, and choosing the MHWP the patient already has changes nothing.</sub>

  <sub>**Code:** [`app/services/admin.py`](app/services/admin.py), [`app/cli/admin_menu.py`](app/cli/admin_menu.py).</sub>

- [x] **b.** Edit MHWPs and patients’ information.

  <sub>**Plan:** First and last name and email for both; emergency contact email and conditions for a patient; specialisation (up to 100 characters) for an MHWP. A blank answer keeps the current value, every field is validated in the service as well as at the prompt, and the record is saved immediately. Administrator accounts are not editable.</sub>

  <sub>**Code:** [`app/services/admin.py`](app/services/admin.py), [`app/cli/admin_menu.py`](app/cli/admin_menu.py).</sub>

- [x] **c.** Delete a user (MHWP or patient) record.

  <sub>**Plan:** Asks for confirmation; also deletes a patient's appointments and records, or an MHWP's appointments and allocations</sub>

  <sub>**Code:** [`app/storage/repository.py`](app/storage/repository.py), [`app/services/admin.py`](app/services/admin.py), [`app/cli/admin_menu.py`](app/cli/admin_menu.py).</sub>

- [ ] **d.** Disable a user (MHWP or patient) record. Once disabled, the user is still in the system, can login/logout but no change can be made. All features are disabled.

  <sub>**Plan:** A disabled user can log in, the menu shows "Account disabled, view only", and every change is refused</sub>

  <sub>**State:** The administrator can disable and re-enable a patient or an MHWP, and `AdminService` refuses every write by a disabled administrator while leaving the listings readable. Administrator accounts cannot be disabled. Unchecked until the patient and MHWP services refuse their own writes the same way.</sub>

  <sub>**Code:** [`app/services/admin.py`](app/services/admin.py), [`app/services/base.py`](app/services/base.py), [`app/services/auth.py`](app/services/auth.py).</sub>

- [x] **e.** Display a summary of all related details, including, patients, MHWPs, their allocations. Number of confirmed bookings per MHWP for the current week, etc.

  <sub>**Plan:** A *Service statistics* submenu with three views. **User statistics:** counts of patients, MHWPs, unallocated patients and disabled users. **Allocations:** patients per MHWP, busiest first, with `!` against any active MHWP carrying at least `CASELOAD_OVERLOAD_FACTOR` times the mean caseload. **Bookings:** confirmed bookings per MHWP this week (Monday to Sunday) and all time, plus the share confirmed within 24 hours of being requested.</sub>

  <sub>The mean caseload covers only MHWPs who are not disabled, since a disabled account cannot take on work. Disabled MHWPs still appear, so that patients left behind an account can be reallocated, but are never flagged. A statistic that cannot be worked out — a wait time for bookings saved before the timestamps existed, or a caseload comparison when no MHWP is active — is shown as `-` rather than as a zero.</sub>

  <sub>**Code:** [`app/services/analytics.py`](app/services/analytics.py), [`app/cli/statistics_menu.py`](app/cli/statistics_menu.py), [`app/cli/admin_menu.py`](app/cli/admin_menu.py).</sub>

#### (b) The patient

- [x] **a.** Edits their own personal information. This includes name, email, and emergency contact email.

  <sub>**Plan:** Name, email, emergency contact email; format checks; cannot change username or role</sub>

  <sub>**Code:** [`app/services/patient.py`](app/services/patient.py), [`app/cli/patient_menu.py`](app/cli/patient_menu.py).</sub>

- [x] **b.** Describe their mood of the day using a colour code and add comments. Refer to Figure 1.

  <sub>**Plan:** Level 1–6, comment optional; one entry per day, asks before overwriting; shows colour name and number. Mood trend shows the 7-day and 30-day averages, the longest low-mood streak, and whether the trend is up, down or flat, and says this is for information only, not a diagnosis.</sub>

  <sub>**Code:** [`app/models/mood.py`](app/models/mood.py), [`app/services/patient.py`](app/services/patient.py), [`app/services/analytics.py`](app/services/analytics.py), [`app/cli/patient_menu.py`](app/cli/patient_menu.py).</sub>

- [ ] **c.** Enter their journaling text. Each entry should be saved with latest date/time.

  <sub>**Plan:** Writing is up to the patient; timestamp added on save; listed newest first; patient can read their own entries</sub>

  <sub>**Code:** [`app/models/journal.py`](app/models/journal.py), [`app/services/patient.py`](app/services/patient.py), [`app/cli/patient_menu.py`](app/cli/patient_menu.py).</sub>

- [x] **d.** Access meditation and relaxation exercises based on a keyword search. You can search and fetch results from existing resources such as https://www.freemindfulness.org/download or https://insighttimer.com/guided-meditations. You can either point to the URLs of the results (audios or videos) or embed the results into your application for the user to play directly.

  <sub>**Plan:** Keyword search; a helpful message when nothing matches; opens the chosen item in the browser; shows the source</sub>

  <sub>**Code:** [`app/models/resource.py`](app/models/resource.py), [`app/services/resources.py`](app/services/resources.py), [`app/cli/patient_menu.py`](app/cli/patient_menu.py).</sub>

- [x] **e.** Book/cancel an appointment with their MHWP. The selection should be done on the MHWP’s calendar (either text-based if you are using a command line application or on a calendar widget if using a graphical user interface). The booking needs to be confirmed by the MHWP.

  <sub>**Plan:** Only with their own MHWP; only future, in-hours, free slots; cancelling asks for confirmation</sub>

  <sub>**Code:** [`app/models/appointment.py`](app/models/appointment.py), [`app/services/booking.py`](app/services/booking.py), [`app/cli/calendar_view.py`](app/cli/calendar_view.py), [`app/cli/patient_menu.py`](app/cli/patient_menu.py).</sub>

- [x] **f.** Receive an email for every booking confirmation by the MHWP or cancellation (either done by the patient or the MHWP).

  <sub>**Plan:** Sent on confirmation and on cancellation by either side; real email or written to outbox with a message</sub>

  <sub>**Code:** [`app/services/email.py`](app/services/email.py), [`app/services/booking.py`](app/services/booking.py).</sub>

#### (c) The MHWP

- [x] **a.** Displays his/her calendar with requested and confirmed appointments.

  <sub>**Plan:** Week view; requested and confirmed shown differently; can move to the next week</sub>

  <sub>**Code:** [`app/services/booking.py`](app/services/booking.py), [`app/cli/calendar_view.py`](app/cli/calendar_view.py), [`app/cli/mhwp_menu.py`](app/cli/mhwp_menu.py).</sub>

- [x] **b.** Confirm or cancel an appointment made by a patient (email sent to both his/her and the patient email addresses).

  <sub>**Plan:** Only valid state changes allowed; email to both sides; optional cancellation reason</sub>

  <sub>**Code:** [`app/services/booking.py`](app/services/booking.py), [`app/services/email.py`](app/services/email.py), [`app/cli/mhwp_menu.py`](app/cli/mhwp_menu.py).</sub>

- [x] **c.** Add information to a patient’s record, such as condition, notes, etc

  <sub>**Plan:** Notes carry date and author; append only, never deleted or modified</sub>

  <sub>**Reason:** Notes cannot be edited or deleted to preserve an audit trail and prevent unauthorised or accidental changes to the patient's record. This keeps a clear record of who added each note and when.</sub>

  <sub>**Code:** [`app/services/mhwp.py`](app/services/mhwp.py), [`app/cli/records_menu.py`](app/cli/records_menu.py).</sub>

- [x] **d.** To make things easier, you can let the MHWP select a set of mental conditions from a predefined list such as anxiety, depression, etc.

  <sub>**Plan:** List based on the NHS public conditions index; multi-select by number; no free text</sub>

  <sub>**Code:** [`app/utils/constants.py`](app/utils/constants.py), [`app/utils/validators.py`](app/utils/validators.py), [`app/services/mhwp.py`](app/services/mhwp.py).</sub>

- [x] **e.** Display on a dashboard a summary of all his/her patients’ data and a chart per patient with their mood tracking information.

  <sub>**Plan:** MHWP menu, Dashboard. One row per allocated patient: latest mood, 7-day average, current low-mood streak and next appointment. The mood trend under the table gives the 7-day average, the 30-day average, the longest low-mood streak and the trend (up, down or flat). Choosing a patient prints a 14-day text chart and saves an HTML chart in `data/exports/`. After three days in a row at level 2 or below, the MHWP sees an alert at login and is emailed. The alert, the trend and the chart say this is for information only, not a diagnosis. The thresholds live in `app/utils/constants.py`.</sub>

  <sub>**Code:** [`app/services/analytics.py`](app/services/analytics.py), [`app/cli/charts.py`](app/cli/charts.py), [`app/cli/mhwp_menu.py`](app/cli/mhwp_menu.py), [`app/storage/seed.py`](app/storage/seed.py), [`app/utils/constants.py`](app/utils/constants.py).</sub>

### Demo accounts (Note 1)

- [x] Note 1: to simplify the testing process and assessment of your application, make sure the usernames are patient1, patient2, mhwp1, mhwp2, etc, and all passwords set to the empty string.

  <sub>**Code:** [`app/storage/seed.py`](app/storage/seed.py).</sub>

### Persistence

- [x] All information edited in the system, should be persistent across sessions; meaning that if you make a change and close your application, the last changes should be shown when you restart your application again.

  <sub>**Code:** [`app/storage/repository.py`](app/storage/repository.py).</sub>

### Data integrity

- [ ] All information entered into the system, should be realistic. i.e. the system should not accept made up mental conditions, impossible dates, infeasible names. Your system should prompt the user to enter information which is correct.

  <sub>**Code:** [`app/utils/validators.py`](app/utils/validators.py), [`app/cli/prompts.py`](app/cli/prompts.py).</sub>

## Project files

```text
therapyl1nk/
├── main.py          # startup, demo data and reset command
├── README.md
├── INTERFACE.md     # shared interfaces between modules
├── app/
│   ├── models/      # record classes and dictionary conversions
│   │   ├── __init__.py
│   │   ├── appointment.py
│   │   ├── assessment.py
│   │   ├── journal.py
│   │   ├── mood.py
│   │   ├── resource.py
│   │   └── user.py
│   ├── storage/     # JSON storage and demo data
│   │   ├── __init__.py
│   │   ├── repository.py
│   │   └── seed.py
│   ├── services/    # authentication and application services
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── analytics.py
│   │   ├── assessment.py
│   │   ├── auth.py
│   │   ├── base.py
│   │   ├── booking.py
│   │   ├── email.py
│   │   ├── mhwp.py
│   │   ├── patient.py
│   │   └── resources.py
│   ├── cli/         # application loop, shared prompts and role menus
│   │   ├── admin_menu.py
│   │   ├── assessment_menu.py
│   │   ├── app.py
│   │   ├── calendar_view.py
│   │   ├── charts.py
│   │   ├── mhwp_menu.py
│   │   ├── patient_menu.py
│   │   ├── prompts.py
│   │   ├── records_menu.py
│   │   ├── safety_menu.py
│   │   └── statistics_menu.py
│   ├── utils/       # constants, dates, validation and errors
│   │   ├── __init__.py
│   │   ├── constants.py
│   │   ├── dates.py
│   │   ├── errors.py
│   │   └── validators.py
│   └── __init__.py
├── resources/       # resource catalogues and questionnaire definitions
│   ├── meditations.json
│   ├── questionnaires.json
│   └── questionnaires.schema.json
├── tests/           # automated tests
└── data/            # JSON files created as records are saved
    ├── appointments.json
    ├── assessments.json
    ├── audit_log.json
    ├── email_log.json
    ├── journals.json
    ├── moods.json
    └── users.json
```

The first run creates `users.json`; other data files appear when their collections are saved.
