from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Assessment:
    id: int
    patient_id: int
    kind: str
    answers: list[int]
    total: int
    band: str
    taken_at: str

    def to_dict(self) -> dict:
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict) -> Assessment:
        raise NotImplementedError
