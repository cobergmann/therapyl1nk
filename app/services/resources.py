"""Meditation and relaxation resources, P-d (P3).

The catalogue is resources/meditations.json: a JSON list of Resource records
(shape in schema.md), each with a source URL. Tags come only from
constants.RESOURCE_TAGS.
"""

from pathlib import Path
from typing import List

from app.models.resource import Resource


class ResourceService:
    """Read only and needs no session, so it does not inherit BaseService."""

    def __init__(self, catalog_path: Path):
        # Only store the path here; read the file when it is needed, so a missing
        # catalogue cannot stop the whole application from starting.
        self.catalog_path = Path(catalog_path)

    def all(self) -> List[Resource]:
        """Every resource in the catalogue, by id."""
        raise NotImplementedError("P3: ResourceService.all")

    def search(self, keyword: str) -> List[Resource]:
        """P-d: split the keyword into words and match each one (ignoring case)
        against the title, tags and description. More matching words rank higher;
        ties are broken by title A-Z, so the order is the same on every run.
        No match -> an empty list (the menu then suggests some tags)."""
        raise NotImplementedError("P3: ResourceService.search (P-d)")

    def open(self, resource: Resource) -> bool:
        """Open resource.url in the web browser (webbrowser.open); return whether it worked."""
        raise NotImplementedError("P3: ResourceService.open")
