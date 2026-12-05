import json
import re
import webbrowser
from pathlib import Path

from app.models.mood import MoodEntry
from app.models.resource import Resource
from app.models.user import Patient
from app.utils.errors import AppError, DataFileError, ValidationError
from app.utils.validators import validate_text

# resources.py lives in <project>/app/services/, so the project folder is two levels up.
# The menu / build_services can pass DEFAULT_CATALOG_PATH to ResourceService.
DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[2] / "resources" / "meditations.json"

# How many points one matching query word earns, depending on WHERE it matched.
TITLE_POINTS = 3
TAG_POINTS = 3
DESCRIPTION_POINTS = 1

# A search phrase longer than this is not a keyword (also stops absurd input).
MAX_KEYWORD_LENGTH = 100

# Only these link types may be opened. The catalogue is a data file, so we never trust it
# to open anything other than a normal web page (for example file:// would be unsafe).
ALLOWED_URL_PREFIXES = ("http://", "https://")

RECOMMEND_COUNT = 3     # plan: "exercises for today" shows 3
LOW_MOOD_MAX = 3        # average at or below this -> low-mood tags (scale is 1-6)
HIGH_MOOD_MIN = 5       # average at or above this -> high-mood tags

LOW_MOOD_TAGS = {"low mood", "depression"}
HIGH_MOOD_TAGS = {"high mood", "happiness"}
GENERAL_TAGS = {"mindfulness", "relaxation", "breathing", "guided meditation"}

class ResourceService:
    """Read only, no session needed"""

    def __init__(self, catalog_path: Path):
        """Initialize the ResourceService with the path to the catalog of mental health services.
           Reads resources/meditations.json
        """
        self.catalog_path = Path(catalog_path)

        # Read the file ONCE here, not on every search: the catalogue never changes while the
        # app is running (the model docstring says it is "never written back").
        self._resources = self._load(self.catalog_path)

    @staticmethod
    def _load(path: Path) -> list[Resource]:
        """Read the catalogue file and turn every entry into a Resource.

        Any problem with the file becomes a DataFileError. That is an AppError, so the menu
        shows one friendly line instead of a traceback (the same rule the Repository follows).
        """
        try:
            # "utf-8-sig" reads normal UTF-8 and also skips the invisible marker (BOM) that
            # some Windows editors add at the start of a file.
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as error:  # missing file, no permission, invalid encoding
            raise DataFileError(f"Cannot read the resource catalogue ({path.name}).") from error

        try:
            records = json.loads(text)
        except json.JSONDecodeError as error:           # includes a completely empty file
            raise DataFileError(f"The resource catalogue ({path.name}) is damaged.") from error

        if not isinstance(records, list):
            raise DataFileError(f"The resource catalogue ({path.name}) must be a list of resources.")

        resources = []
        for position, record in enumerate(records, start=1):
            try:
                if not isinstance(record, dict):
                    raise TypeError
                # Resource.from_dict (models/resource.py) needs id, title, source, url,
                # minutes, kind, tags and description; a missing key raises KeyError.
                resource = Resource.from_dict(record)
            except (KeyError, TypeError) as error:
                raise DataFileError(
                    f"Resource number {position} in the catalogue is incomplete."
                ) from error

            # from_dict only checks that the fields EXIST, not that they have the right type.
            # Check once here, so a typo in the JSON is reported at start-up instead of
            # crashing a search later.
            if not (
                isinstance(resource.id, int)
                and isinstance(resource.title, str)
                and isinstance(resource.source, str)
                and isinstance(resource.url, str)
                and isinstance(resource.kind, str)
                and isinstance(resource.description, str)
                and isinstance(resource.minutes, int)
                and isinstance(resource.tags, list)
                and all(isinstance(tag, str) for tag in resource.tags)
            ):
                raise DataFileError(f"Resource number {position} has a field of the wrong type.")

            resources.append(resource)
        return resources

    def search(self, keyword: str) -> list[Resource]:
        """Search titles, tags and descriptions and rank matching resources."""

        # A resource that matches every word is preferred. If no resource matches every
        # word, resources matching at least one word are returned as a fallback.
        if not isinstance(keyword, str):
            raise ValidationError("Please enter a keyword to search for.")

        # validate_text (validators.py) strips spaces and enforces a length limit.
        # It lets "" through (optional fields use it), so a blank search is rejected here.
        keyword = validate_text(keyword, MAX_KEYWORD_LENGTH)
        if not keyword:
            raise ValidationError("Please enter a keyword to search for.")

        # "Sleep, anxiety!" -> ["sleep", "anxiety"]. Repeated words do not add extra weight.
        words = list(dict.fromkeys(re.findall(r"[a-z0-9']+", keyword.lower())))
        if not words:
            raise ValidationError("Please enter a keyword made of letters or numbers.")

        scored = []
        for resource in self._resources:
            score, matched = self._score(resource, words)
            if matched > 0:
                scored.append((score, matched, resource))

        full_matches = [item for item in scored if item[1] == len(words)]
        chosen = full_matches or scored

        # Most matching words first, then most points, then alphabetical. Putting the word count
        # first means a resource matching two words always beats one matching a single word.
        chosen.sort(key=lambda item: (-item[1], -item[0], item[2].title.lower(), item[2].id or 0))
        return [resource for _score, _matched, resource in chosen]

    @staticmethod
    def _tokens(text: str) -> set[str]:
        """Split text into lower-case words: "Panic attacks!" -> {"panic", "attacks"}."""
        return set(re.findall(r"[a-z0-9']+", text.lower()))

    @staticmethod
    def _score(resource: Resource, words: list[str]) -> tuple[int, int]:
        """Return (points, number of query words that matched) for one resource.

        A query word matches when it is the START of a word in the text, so "breath" still
        finds "breathing", but "thing" no longer matches inside "breathing". Each word earns
        points in every place it matches: title, tags, description (once per field).
        """
        title_words = ResourceService._tokens(resource.title)
        tag_words = ResourceService._tokens(" ".join(resource.tags))
        description_words = ResourceService._tokens(resource.description)

        score = 0
        matched = 0
        for word in words:
            points = 0
            if any(token.startswith(word) for token in title_words):
                points += TITLE_POINTS
            if any(token.startswith(word) for token in tag_words):
                points += TAG_POINTS
            if any(token.startswith(word) for token in description_words):
                points += DESCRIPTION_POINTS
            if points:
                matched += 1
                score += points
        return score, matched

    def open(self, resource: Resource) -> None:
        """Open the resource in the default web browser.
            webbrowser.open(resource.url)
        """
        if not isinstance(resource.url, str) or not resource.url.lower().startswith(ALLOWED_URL_PREFIXES):
            raise ValidationError("This resource does not have a valid web link.")

        # webbrowser.open returns False (it does not raise) when no browser could be started,
        # for example on a machine with no desktop. Tell the patient and show the link so
        # they can copy it by hand.
        if not webbrowser.open(resource.url):
            raise AppError(f"Could not open a browser. You can copy this link instead: {resource.url}")

    def recommend(self, patient: Patient, recent_moods: list[MoodEntry]) -> list[Resource]:
        """Recommend up to RECOMMEND_COUNT resources for this patient (extension).

        1. Conditions -> tags: the catalogue's condition tags are the lower-case CONDITIONS
           names, so "Anxiety" simply becomes "anxiety".
        2. Mood -> tags: average the recent mood levels; a low average wants LOW_MOOD_TAGS,
           a high average wants HIGH_MOOD_TAGS, anything in between adds nothing.
        3. Rank by exact tag overlap. If no personalized tags match, fall back to broadly
           applicable mindfulness, relaxation, and breathing resources.
        4. Ties are broken by title then id, so the result is the same on every run.

        If no personalized tags match, falls back to broadly applicable mindfulness,
        relaxation, and breathing resources. Read only; the menu decides how to show the result.
        """
        wanted = {condition.strip().lower() for condition in patient.conditions}

        if recent_moods:
            average = sum(mood.level for mood in recent_moods) / len(recent_moods)
            if average <= LOW_MOOD_MAX:
                wanted |= LOW_MOOD_TAGS
            elif average >= HIGH_MOOD_MIN:
                wanted |= HIGH_MOOD_TAGS

        scored = []
        for resource in self._resources:
            overlap = len({tag.lower() for tag in resource.tags} & wanted)
            if overlap > 0:
                scored.append((overlap, resource))

        if not scored:
            for resource in self._resources:
                overlap = len({tag.lower() for tag in resource.tags} & GENERAL_TAGS)
                if overlap > 0:
                    scored.append((overlap, resource))

        scored.sort(key=lambda item: (-item[0], item[1].title.lower(), item[1].id or 0))
        return [resource for _overlap, resource in scored[:RECOMMEND_COUNT]]