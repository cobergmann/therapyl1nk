"""Mood charts for the dashboard (P5)."""

from pathlib import Path
from typing import List

from app.models.mood import MoodEntry
from app.models.user import Patient


def write_html_chart(patient: Patient, moods: List[MoodEntry], out_dir: Path) -> Path:
    """Write <out_dir>/<username>_mood.html: an HTML page with an inline SVG line
    chart of the moods, each point coloured from constants.MOOD_COLOURS_HEX and
    the level names on the axis. No plotting library. Creates out_dir if needed
    and returns the file's path; a patient with no moods gets a page saying so.
    The menu opens it with webbrowser.open."""
    raise NotImplementedError("P5: write_html_chart (M-e)")
