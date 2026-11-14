"""P1 storage support for P6 assessment records."""

from pathlib import Path

from app.storage.repository import Repository
from tests.base import RepoTestCase


class TestAssessmentStorage(RepoTestCase):
    def assessment_record(self, patient_id: int, kind: str = "GAD7") -> dict:
        """Build a record using P6's assessment fields."""
        return {
            "patient_id": patient_id,
            "kind": kind,
            "answers": [0] * (9 if kind == "PHQ9" else 7),
            "total": 0,
            "band": "minimal",
            "taken_at": "2026-11-14T10:00",
        }

    def test_save_reload_find_update_and_delete_assessments(self) -> None:
        patient_id = self.login("patient1").user.id
        record = self.assessment_record(patient_id)
        record_id = self.repo.add("assessments", record)
        self.assertEqual(record_id, 1)
        restarted = Repository(self.repo.data_folder)
        self.assertEqual(restarted.get("assessments", record_id), record)
        self.assertEqual(restarted.find("assessments", patient_id=patient_id, kind="GAD7"), [record])
        record["answers"][0] = 1
        record["total"] = 1
        restarted.update("assessments", record)
        self.assertEqual(self.repo.get("assessments", record_id)["total"], 1)
        restarted.delete("assessments", record_id)
        self.assertEqual(self.repo.get_all("assessments"), [])

    def test_deleting_patient_removes_only_their_assessments(self) -> None:
        alice = self.login("patient1").user.id
        omar = self.login("patient2").user.id
        self.repo.add("assessments", self.assessment_record(alice, "PHQ9"))
        self.repo.add("assessments", self.assessment_record(alice))
        kept_id = self.repo.add("assessments", self.assessment_record(omar))
        self.repo.delete_user_and_records(alice)
        self.assertEqual(self.repo.find("assessments", patient_id=alice), [])
        self.assertEqual(len(self.repo.get_all("assessments")), 1)
        self.assertEqual(self.repo.get("assessments", kept_id)["patient_id"], omar)

    def test_deleting_mhwp_preserves_patient_assessments(self) -> None:
        patient = self.login("patient1").user
        record_id = self.repo.add("assessments", self.assessment_record(patient.id))
        self.repo.delete_user_and_records(patient.mhwp_id)
        self.assertIsNone(self.repo.get("users", patient.id)["mhwp_id"])
        self.assertIsNotNone(self.repo.get("assessments", record_id))

    def test_delete_all_removes_assessment_file(self) -> None:
        patient_id = self.login("patient1").user.id
        self.repo.add("assessments", self.assessment_record(patient_id))
        self.repo.delete_all()
        self.assertEqual(self.repo.get_all("assessments"), [])
        self.assertEqual(list(Path(self.tmp.name).glob("*.json")), [])
