## DISCLAIMER: The contents of this file have been written with the assistance of AI

# P1 skeleton interfaces

These are planned interfaces. Function and method bodies raise
`NotImplementedError`; no application behaviour is implemented in this PR.

## Models

`app/models/` defines `User`, `Admin`, `MHWP`, `Patient`, `Appointment`,
`MoodEntry`, `JournalEntry` and `Resource`. Constructor parameters specify the
planned fields. Records provide `to_dict()` and `from_dict(data)` interfaces.
`user_from_dict(data)` will select the appropriate user subclass.

## Storage

`Repository(data_folder)` will manage these collections: `users`,
`appointments`, `moods`, `journals` and `email_log`.

| Method | Planned return value |
|---|---|
| `get_all(collection)` | List of record dictionaries |
| `get(collection, record_id)` | Record dictionary or `None` |
| `find(collection, **conditions)` | Matching record dictionaries |
| `add(collection, record)` | New record ID |
| `update(collection, record)` | `None` |
| `delete(collection, record_id)` | `None` |
| `get_user_by_username(username)` | User dictionary or `None` |
| `delete_user_and_records(user_id)` | `None` |
| `delete_all()` | `None` |

## Authentication

`Session(user)` will hold the logged-in user in `session.user`.
`AuthService(repo).login(username, password)` will return a `Session` or raise
`AuthError` for invalid credentials, matching P2's menu and base service interfaces.

## Errors and startup

`app/utils/errors.py` declares the shared `AppError` subclasses, including
`ValidationError`, `PermissionDenied`, `NotFound` and `AuthError`.

`create_demo_data(repo)` will populate demo users. `main()` will initialise the
data folder, handle `--reset` and start the CLI. P2 owns the CLI menu loop.
