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
