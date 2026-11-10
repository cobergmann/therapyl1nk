# therapyl1nk

A mental health management system for Group 1's coursework in COMP0066.

## Requirements

- Python 3.9 or newer
- NumPy and Pandas (installed on the lab and assessor machines)

Nothing else needs installing.

## Setup (once per machine)

A virtual environment (`.venv`) keeps NumPy and Pandas for this project apart
from the rest of your computer. `.venv` is git-ignored, so it is never committed.

First check that Python is 3.9 or newer: `python3 --version` on macOS/Linux,
`py --version` on Windows.

**macOS / Linux**

```
cd therapyl1nk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy pandas
```

On Ubuntu or Debian, if `python3 -m venv` fails, run `sudo apt install python3-venv` first.

**Windows (PowerShell)**

```
cd therapyl1nk
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install numpy pandas
```

If PowerShell says running scripts is disabled, run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.

**Windows (Command Prompt)**

```
cd therapyl1nk
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install numpy pandas
```

**Every time you open a new terminal**, activate it again:

| System | Command |
|---|---|
| macOS / Linux | `source .venv/bin/activate` |
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| Windows Command Prompt | `.venv\Scripts\activate.bat` |

The prompt then starts with `(.venv)` and `python` means this project's Python
(on every system). `deactivate` leaves it. You can also skip activating and
call the Python inside it directly: `.venv/bin/python main.py` (macOS/Linux) or
`.venv\Scripts\python main.py` (Windows). In VS Code or PyCharm, pick `.venv` as
the interpreter.

## Run

With the virtual environment active:

```
python main.py            # start the application
python main.py --check    # check Python, NumPy, Pandas and the data files
python main.py --reset    # delete all saved changes and recreate the demo data
```

The first run creates the `data/` folder with the demo data.

## Test accounts

Every password is empty, so just press Enter at the password prompt.

| Role | Usernames |
|---|---|
| Administrator | `admin` |
| MHWP | `mhwp1`, `mhwp2`, `mhwp3` |
| Patient | `patient1` ... `patient8` (`patient8` has no MHWP yet) |

## Keys

The same keys work in every menu and at every question:

| Key | What it does |
|---|---|
| `1`, `2`, ... | choose a menu option |
| `b` | back: leave this question or screen and go back one step |
| `q` | log out and return to the login screen (at the login screen: quit the program) |
| Enter | skip an optional answer, or keep the current value |
| Ctrl+C | quit at any time; everything is already saved |

Every question shows what you can type in square brackets, in the same order:
the answers, what Enter does, then `b = back, q = log out`. For example:

```
Choose [1-5, q = log out]:
Edit which user? [1-11, b = back, q = log out]:
Delete this user? [y/n, Enter = no, b = back, q = log out]:
First name (now: Alice) [Enter = keep, b = back, q = log out]:
```

## Tests

```
python -m unittest discover -s tests -t .
```

Tests marked "skipped" belong to features that are not written yet; the number
of skipped tests is the group's progress bar.

## Where things are

```
main.py              entry point (--check, --reset)
schema.md            data shapes and conventions - read this first
TODO.md              who does what next: every unwritten function, per person
app/cli/             menus and input helpers
app/services/        business rules
app/models/          dataclasses
app/storage/         JSON repository and demo data
app/utils/           constants, dates, errors, validators
resources/           meditation catalogue (read only)
tests/               unit tests (each test uses its own temporary data folder)
data/                created at run time: *.json, outbox/, exports/, logs/app.log
```

## Email

Without a `config.json`, emails are saved as text files in `data/outbox/`.
To send real emails, copy `config.example.json` to `config.json` and fill it in.
