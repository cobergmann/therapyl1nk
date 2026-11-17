"""P5: terminal and HTML mood charts."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from app.models.mood import MoodEntry
from app.models.user import Patient
from app.utils.constants import MOOD_LEVELS

# MOOD_LEVELS stores colour names. SVG needs a hex value for each name.
_HEX = {
    "dark green": "#1b7f3a",
    "light green": "#7dcea0",
    "yellow": "#f4d03f",
    "orange": "#e67e22",
    "red": "#e74c3c",
    "dark red": "#922b21",
}


def text_bar_chart(moods: list[MoodEntry], days: int = 14) -> str:
    """One line per day: date, a # bar (length = level * 2), and the level name.

    The bar stays as # where a terminal cannot show block characters.
    """
    window = _recent_moods(moods, days)
    if not window:
        return "No mood entries."
    lines = []
    for mood in window:
        label, _colour = MOOD_LEVELS.get(mood.level, (str(mood.level), ""))
        bar = "#" * (max(mood.level, 0) * 2)
        lines.append(f" {mood.date}  {bar:<12}  {mood.level} {label}")
    return "\n".join(lines)


def write_html_chart(patient: Patient, moods: list[MoodEntry], out_dir: Path) -> Path:
    """Write an HTML page with an inline SVG line chart and return its path.

    Each point uses the colour from MOOD_LEVELS. The menu opens the file in a browser.
    The page says the chart is for information only, not a diagnosis.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    username = patient.username or "patient"
    path = out_dir / f"{username}_mood.html"
    ordered = sorted(moods, key=lambda mood: mood.date)
    path.write_text(_html_page(patient.full_name(), ordered), encoding="utf-8")
    return path


def _recent_moods(moods: list[MoodEntry], days: int) -> list[MoodEntry]:
    """Moods on the last `days` calendar days, ending on the latest entry."""
    if not moods or days < 1:
        return []
    ordered = sorted(moods, key=lambda mood: mood.date)
    latest = date.fromisoformat(ordered[-1].date)
    start = latest - timedelta(days=days - 1)
    return [mood for mood in ordered if date.fromisoformat(mood.date) >= start]


def _html_page(name: str, moods: list[MoodEntry]) -> str:
    """A single HTML page. The chart is drawn with inline SVG, with no extra libraries."""
    title = _escape(name)
    width, height = 720, 320
    left, right, top, bottom = 48, 16, 24, 48
    plot_w = width - left - right
    plot_h = height - top - bottom

    def y_of(level: int) -> float:
        return top + (6 - level) / 5 * plot_h

    count = len(moods)
    points = []
    circles = []
    for index, mood in enumerate(moods):
        x = left if count == 1 else left + index * plot_w / (count - 1)
        y = y_of(mood.level)
        points.append(f"{x:.1f},{y:.1f}")
        label, colour = MOOD_LEVELS.get(mood.level, (str(mood.level), "yellow"))
        circles.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{_HEX.get(colour, "#888888")}">'
            f"<title>{_escape(mood.date)} {mood.level} {_escape(label)}</title></circle>"
        )
    polyline = ""
    if len(points) >= 2:
        polyline = (
            '<polyline fill="none" stroke="#355c7d" stroke-width="2" points="'
            + " ".join(points)
            + '"/>'
        )
    y_labels = []
    for level in range(1, 7):
        y_labels.append(f'<text x="8" y="{y_of(level) + 4:.1f}" font-size="12">{level}</text>')
    x_labels = []
    if moods:
        for index in (0, count // 2, count - 1):
            mood = moods[index]
            x = left if count == 1 else left + index * plot_w / (count - 1)
            x_labels.append(
                f'<text x="{x:.1f}" y="{height - 12}" font-size="11" text-anchor="middle">'
                f"{_escape(mood.date)}</text>"
            )
    chart = "No mood entries."
    if moods:
        chart = (
            f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">'
            '<rect width="100%" height="100%" fill="#f7f7f5"/>'
            + "".join(y_labels)
            + polyline
            + "".join(circles)
            + "".join(x_labels)
            + "</svg>"
        )
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>Mood chart — {title}</title>\n</head>\n<body>\n"
        f"<h1>{title}</h1>\n"
        "<p>For information only, not a diagnosis.</p>\n"
        f"{chart}\n</body>\n</html>\n"
    )


def _escape(text: str) -> str:
    """Make a name or date safe to place in HTML."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
