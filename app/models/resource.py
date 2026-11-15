"""P1: resource model fields and conversion interfaces."""

from __future__ import annotations


class Resource:
    """One meditation or relaxation exercise."""

    def __init__(
        self,
        title: str,
        source: str,
        url: str,
        minutes: int,
        kind: str,
        tags: list[str],
        description: str = '',
        resource_id: int | None = None,
    ) -> None:
        """Make a resource."""
        self.id = resource_id
        self.title = title
        self.source = source          # website it comes from
        self.url = url                # link to the exercise
        self.minutes = minutes        # length in minutes
        self.kind = kind              # e.g. "audio" or "video"
        self.tags = tags              # list of keywords
        self.description = description


    @classmethod
    def from_dict(cls, data: dict) -> Resource:
        """Load a resource from a catalogue dictionary."""
        return cls(data["title"], data["source"], data["url"], data["minutes"],
                   data["kind"], data["tags"], description=data["description"],
                   resource_id=data["id"])
