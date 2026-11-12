"""P1 skeleton: resource model fields and conversion interfaces."""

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
        raise NotImplementedError


    @classmethod
    def from_dict(cls, data: dict) -> Resource:
        """Load a resource from a catalogue dictionary."""
        raise NotImplementedError
