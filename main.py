"""TherapyLink entry point (P1).

    python main.py            run the application
    python main.py --check    check Python, NumPy, Pandas and the data folder
    python main.py --reset    delete the saved data and recreate the demo data

The data/ folder is created on the first run, with the demo accounts admin,
mhwp1-mhwp3 and patient1-patient8, all with an empty password.
"""

import argparse
import importlib
import logging
import os
import platform
import sys
from pathlib import Path
from typing import List, Optional

from app.cli.app import run
from app.storage.repository import Repository
from app.storage.seed import ensure_seed_data, reset
from app.utils.constants import DATA_DIR, LOG_FILE_NAME, LOGS_DIR_NAME, Collection
from app.utils.errors import DataFileError

log = logging.getLogger("therapylink")


def main(argv: Optional[List[str]] = None) -> int:
    """Do one of: --check, --reset, or run the application."""
    parser = argparse.ArgumentParser(prog="python main.py",
                                     description="TherapyLink - mental health support platform.")
    parser.add_argument("--check", action="store_true",
                        help="check Python, NumPy, Pandas and the data folder, then exit")
    parser.add_argument("--reset", action="store_true",
                        help="delete the saved data and recreate the demo data, then exit")
    args = parser.parse_args(argv)

    data_dir = DATA_DIR
    setup_logging(data_dir)
    if args.check:
        return run_check(data_dir)
    if args.reset:
        return run_reset(data_dir)
    try:
        repo = Repository(data_dir)
        if ensure_seed_data(repo):
            print("[i]  First run: demo data created in the data folder.")
        for collection in Collection.ALL:   # report a damaged file now, not half way through a menu
            repo.list(collection)
    except DataFileError as error:
        print(f"[x]  {error}")
        return 1
    run(repo, data_dir)
    return 0


def setup_logging(data_dir: Path) -> None:
    """Write log messages to data/logs/app.log, never to the screen."""
    log_dir = Path(data_dir) / LOGS_DIR_NAME
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(log_dir / LOG_FILE_NAME, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    logging.getLogger().setLevel(logging.INFO)
    logging.getLogger().addHandler(handler)


def run_reset(data_dir: Path) -> int:
    """--reset: ask first, then delete data/*.json and recreate the demo data."""
    print("This deletes every change saved in the data folder and recreates the demo data.")
    try:
        answer = input("Continue? [y/n, Enter = no]: ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print()
        answer = ""
    if answer not in ("y", "yes"):
        print("[i]  Nothing was changed.")
        return 0
    reset(data_dir)
    log.info("Data reset to the demo data")
    print("[ok] Demo data restored. Log in as admin, mhwp1-mhwp3 or patient1-patient8 "
          "(the password is empty).")
    return 0


def run_check(data_dir: Path) -> int:
    """--check: the Python version, NumPy and Pandas, and whether the data folder
    can be read and written. Returns 0 if everything is fine, 1 otherwise."""
    problems = 0
    print("TherapyLink environment check")
    print(f"  Python  {platform.python_version()}")
    for name in ("numpy", "pandas"):
        try:
            print(f"  {name:<7} {importlib.import_module(name).__version__}")
        except ImportError:
            problems += 1
            print(f"  {name:<7} NOT INSTALLED - install it with: python -m pip install {name}")
    try:
        repo = Repository(data_dir)
        counts = ", ".join(f"{len(repo.list(c))} {c}" for c in Collection.ALL)
        print(f"  Data    {data_dir} ({counts})")
    except DataFileError as error:
        problems += 1
        print(f"  Data    {error}")
    if not os.access(data_dir, os.W_OK):
        problems += 1
        print(f"  Data    {data_dir} cannot be written to")
    print("All checks passed." if problems == 0 else f"{problems} problem(s) found.")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
