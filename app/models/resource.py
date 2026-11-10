"""Meditation and relaxation resources (P-d).

Loaded from resources/meditations.json, which ships with the code and is never
written back. The ids there are written by hand, not by the Repository.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from app.models.base import Record


@dataclass
class Resource(Record):
    title: str
    source: str              # "freemindfulness.org"
    url: str                 # opened in the browser
    minutes: int
    kind: str                # "audio" or "video"
    tags: List[str] = field(default_factory=list)   # from constants.RESOURCE_TAGS only
    description: str = ""
    id: Optional[int] = None
