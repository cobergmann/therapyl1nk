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
        """Search for resources that match the given keyword in their name or description.
            Split the keyword into words, match each against title / tags / description, more matches
            rank higher.
        """
        if not isinstance(keyword, str):
            raise ValidationError("Please enter a keyword to search for.")

        # validate_text (validators.py) strips spaces and enforces a length limit.
        # It lets "" through (optional fields use it), so a blank search is rejected here.
        keyword = validate_text(keyword, MAX_KEYWORD_LENGTH)
        if not keyword:
            raise ValidationError("Please enter a keyword to search for.")

        # "Sleep, anxiety!" -> ["sleep", "anxiety"]: lower-case, letters/digits only.
        words = re.findall(r"[a-z0-9']+", keyword.lower())
        if not words:
            raise ValidationError("Please enter a keyword made of letters or numbers.")

        scored = []
        for resource in self._resources:
            score = self._score(resource, words)
            if score > 0:                               # keep only resources that matched something
                scored.append((score, resource))

        # Highest score first; equal scores in alphabetical order so results never jump around.
        scored.sort(key=lambda pair: (-pair[0], pair[1].title.lower(), pair[1].id or 0))
        return [resource for _score, resource in scored]

    @staticmethod
    def _score(resource: Resource, words: list[str]) -> int:
        """Points for one resource: each query word earns points in the best place it matches.

        Matching is "the word appears inside the text", so a patient typing "breath" still
        finds "breathing". A word is counted once per field (repeating it doesn't help).
        """
        title = resource.title.lower()
        description = resource.description.lower()
        tags = [tag.lower() for tag in resource.tags]

        score = 0
        for word in words:
            if word in title:
                score += TITLE_POINTS
            if any(word in tag for tag in tags):
                score += TAG_POINTS
            if word in description:
                score += DESCRIPTION_POINTS
        return score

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
        """Recommend resources based on the patient's recent moods.

            For example, if the patient has been logging low moods, recommend resources that are tagged
            with "low mood" or "depression".
            If the patient has been logging high moods, recommend resources that are tagged with "high
            mood" or "happiness".

            Extension. Map patient.conditions and recent moods to tags, rank by tag overlap, return the top 3.
        """
        raise NotImplementedError