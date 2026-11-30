from __future__ import annotations

from dataclasses import dataclass

from app.utils.dates import datetime_from_str
from app.utils.errors import DataFileError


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
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "kind": self.kind,
            "answers": list(self.answers),
            "total": self.total,
            "band": self.band,
            "taken_at": self.taken_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Assessment:
        if (
            type(data) is not dict
            or type(data.get("id")) is not int
            or data["id"] < 1
            or type(data.get("patient_id")) is not int
            or data["patient_id"] < 1
            or data.get("kind") not in ("PHQ9", "GAD7")
            or type(data.get("answers")) is not list
            or any(
                type(answer) is not int or not 0 <= answer <= 3
                for answer in data["answers"]
            )
            or len(data["answers"]) != (9 if data.get("kind") == "PHQ9" else 7)
            or type(data.get("total")) is not int
            or data["total"] != sum(data["answers"])
            or type(data.get("band")) is not str
            or not data["band"]
            or type(data.get("taken_at")) is not str
        ):
            raise DataFileError("A saved assessment record has missing or invalid fields.")
        try:
            datetime_from_str(data["taken_at"])
        except ValueError as error:
            raise DataFileError("A saved assessment has an invalid timestamp.") from error
        return cls(
            id=data["id"],
            patient_id=data["patient_id"],
            kind=data["kind"],
            answers=list(data["answers"]),
            total=data["total"],
            band=data["band"],
            taken_at=data["taken_at"],
        )
