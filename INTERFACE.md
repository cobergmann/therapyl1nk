## DISCLAIMER: The contents of this file have been written with the assistance of AI

# Shared interfaces

These are planned interfaces. User constructors initialise their fields,
including `self.role = self.ROLE` through `User.__init__`. Other function and
method bodies raise `NotImplementedError`; business logic is not implemented.

## Models

`app/models/` defines `User`, `Admin`, `MHWP`, `Patient`, `Appointment`,
`MoodEntry`, `JournalEntry`, `Assessment` and `Resource`. Constructor
parameters specify the planned fields. Saved records provide
`to_dict() -> dict` and `from_dict(data: dict)` interfaces. The read-only
`Resource` class provides `from_dict(data: dict) -> Resource` only.
`user_from_dict(data)` will select the appropriate user subclass.

## Storage

`Repository(data_folder)` will manage these collections: `users`,
`appointments`, `moods`, `journals`, `assessments` and `email_log`.

| Method                             | Planned return value         |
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

## Questionnaires

`load_questionnaires() -> QuestionnaireSet` loads the questionnaire
definitions. `score(kind, answers) -> tuple[int, str]` returns a total and
score band. `AssessmentService.take(kind, answers) -> Assessment` saves a
patient's assessment, and `history(patient_id, kind=None) -> list[Assessment]`
returns assessment history.

## Authentication

`Session(user)` will hold the logged-in user in `session.user`.
`AuthService(repo).login(username, password)` will return a `Session` or raise
`AuthError` for invalid credentials, matching P2's menu and base service interfaces.

## Errors and startup

`app/utils/errors.py` declares the shared `AppError` subclasses, including
`ValidationError`, `PermissionDenied`, `NotFound` and `AuthError`.

`create_demo_data(repo)` will populate demo users. `main()` will initialise the
data folder, handle `--reset` and start the CLI. P2 owns the CLI menu loop.

## Types and date formats

All P1 functions specify input and return types. IDs are integers; unsaved IDs
and optional allocations use `int | None`. `None` is also returned for missing
records. Mood dates use `YYYY-MM-DD` strings. Appointment start/end and journal
timestamps use `YYYY-MM-DDTHH:MM` strings, matching P2's `DATETIME_FMT`.
