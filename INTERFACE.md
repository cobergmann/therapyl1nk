## DISCLAIMER: The contents of this file have been written with the assistance of AI

# Shared interfaces

User constructors initialise their fields, including `self.role = self.ROLE`
through `User.__init__`. Methods that are not yet implemented raise
`NotImplementedError`.

## Models

`app/models/` defines `User`, `Admin`, `MHWP`, `Patient`, `Appointment`,
`MoodEntry`, `JournalEntry`, `Assessment` and `Resource`. Constructor
parameters specify the fields. Saved records provide
`to_dict() -> dict` and `from_dict(data: dict)` interfaces. The read-only
`Resource` class provides `from_dict(data: dict) -> Resource` only.
`user_from_dict(data)` selects the appropriate user subclass.

## Storage

`Repository(data_folder)` manages these collections: `users`,
`appointments`, `moods`, `journals`, `assessments` and `email_log`.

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

Deleting a patient also removes their appointments, moods, journals and
assessments. Deleting an MHWP removes their appointments and unallocates
their patients; the patients' records are retained.

## Patient service

`PatientService` in `app/services/patient.py` specifies patient profile,
mood, journal, assigned-MHWP and crisis-check operations. These methods are
currently interface definitions and raise `NotImplementedError`.

| Method                                                                              | Return value                       |
| ------------------------------------------------------------------------------------|------------------------------------|
| `update_profile(first_name=None, last_name=None, email=None, emergency_email=None)` | Updated `Patient`                  |
| `mood_today()`                                                                      | Latest `MoodEntry` today or `None` |
| `log_mood(level, comment="", overwrite=False)`                                      | `MoodEntry`                        |
| `list_moods(days=30)`                                                               | List of `MoodEntry` objects        |
| `add_journal(text)`                                                                 | `JournalEntry`                     |
| `list_journals()`                                                                   | List of `JournalEntry` objects     |
| `my_mhwp()`                                                                         | Assigned `MHWP` or `None`          |
| `crisis_check(level)`                                                               | Crisis message or `None`           |

Profile updates change only provided fields and validate each value; supplied
email addresses must be valid. Mood history includes today and the preceding
`days - 1` days. Logging a mood overwrites today's entry only when
`overwrite=True`; otherwise it creates a new entry. Journal entries are for
today, replace an existing entry for that day, and validate empty text.
Journal history is returned most recent first. The crisis-check extension
returns `CRISIS_TEXT` at or below its threshold.

## Resource service

`ResourceService` in `app/services/resources.py` is a read-only service that
does not require a session. Its methods are currently interface definitions
and raise `NotImplementedError`.

| Method                             | Return value                    |
| ---------------------------------- | ------------------------------- |
| `ResourceService(catalog_path)`    | Initialised service             |
| `search(keyword)`                  | Matching `Resource` objects     |
| `open(resource)`                   | `None`                          |
| `recommend(patient, recent_moods)` | Recommended `Resource` objects  |

The catalogue path points to the resource JSON catalogue
(`resources/meditations.json`). Search splits the keyword into words, matches
them against resource titles, tags and descriptions, and ranks resources with
more matches higher. `open(resource)` opens its URL in the default browser.
Recommendations use recent moods to find relevant tags (for example,
low-mood or high-mood support); the extension also maps patient conditions
and moods to tags, ranks by tag overlap, and returns the top three resources.

## Questionnaires

`load_questionnaires() -> QuestionnaireSet` loads the questionnaire
definitions. `score(kind, answers) -> tuple[int, str]` returns a total and
score band. `AssessmentService.take(kind, answers) -> Assessment` saves a
patient's assessment, and `history(patient_id, kind=None) -> list[Assessment]`
returns assessment history.

## Authentication

`Session(user)` holds the logged-in user in `session.user`.
`AuthService(repo).login(username, password)` returns a `Session` or raises
`AuthError` for invalid credentials, matching the menu and base service interfaces.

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

`validate_name` accepts letters, spaces, apostrophes and hyphens, and requires
at least one letter. `validate_email` requires a single `@`, an ASCII local
part of 1 to 64 characters whose dots are single and neither leading nor
trailing, and a dotted domain; the whole address may not exceed 320 characters.
`validate_mood_level` accepts only the keys of `MOOD_LEVELS` in
`app/utils/constants.py`. `validate_conditions` matches each name against
`CONDITIONS` in the same file, ignoring case, and returns the casing used
there, so a saved condition is always spelled the same way.

Empty input raises `ValidationError` in every validator except
`validate_text`, which returns `""`. A caller that lets a field be left blank
therefore skips validation itself instead of relying on the validator.

## Errors and startup

`app/utils/errors.py` declares the shared `AppError` subclasses, including
`ValidationError`, `PermissionDenied`, `NotFound` and `AuthError`.

`create_demo_data(repo)` populates demo users with empty passwords. `main()`
initialises the data folder and creates demo users on the first run.
`--reset` requires `y` or `yes` before clearing all collections, including
assessments, and restoring demo users.

Normal startup currently uses a login loop and a menu placeholder in `main.py`.
The CLI menu loop in `app/cli/app.py` is still to be connected.

## Types and date formats

Function signatures specify input and return types. IDs are integers; unsaved IDs
and optional allocations use `int | None`. `None` is also returned for missing
records. Mood dates use `YYYY-MM-DD` strings. Appointment start/end and journal
timestamps use `YYYY-MM-DDTHH:MM` strings, matching `DATETIME_FMT` in
`app/utils/constants.py`.
