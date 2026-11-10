"""P1: the Repository (JSON files in a temporary folder)."""

import json
import unittest

from app.storage.repository import Repository
from app.utils.constants import Collection, Role
from app.utils.errors import DataFileError, NotFound
from tests.base import temp_repo


class TestRepository(unittest.TestCase):
    def setUp(self):
        self.repo = temp_repo(self)
        self.folder = self.repo.data_dir

    def add_mood(self, patient_id=1, day="2026-11-09", level=3):
        return self.repo.add(Collection.MOODS, {"patient_id": patient_id, "date": day, "level": level})

    def add_people(self):
        """An MHWP with two patients, each with one appointment, mood and journal entry."""
        mhwp = self.repo.add(Collection.USERS, {"username": "mhwp1", "role": Role.MHWP})
        patients = []
        for username in ("patient1", "patient2"):
            patient = self.repo.add(Collection.USERS, {"username": username, "role": Role.PATIENT,
                                                       "mhwp_id": mhwp["id"]})
            self.repo.add(Collection.APPOINTMENTS, {"patient_id": patient["id"], "mhwp_id": mhwp["id"]})
            self.repo.add(Collection.MOODS, {"patient_id": patient["id"], "level": 4})
            self.repo.add(Collection.JOURNALS, {"patient_id": patient["id"], "text": "Hello"})
            patients.append(patient)
        return mhwp, patients[0], patients[1]

    # ---- generic operations
    def test_add_gives_ids_from_1_upwards(self):
        first, second = self.add_mood(), self.add_mood(day="2026-11-10")
        self.assertEqual((first["id"], second["id"]), (1, 2))
        self.assertEqual(self.repo.get(Collection.MOODS, 2)["date"], "2026-11-10")

    def test_add_ignores_an_id_from_the_caller(self):
        self.assertEqual(self.repo.add(Collection.MOODS, {"id": 99, "level": 1})["id"], 1)

    def test_add_many_saves_all_with_consecutive_ids(self):
        saved = self.repo.add_many(Collection.MOODS, [{"level": 1}, {"level": 2}, {"level": 3}])
        self.assertEqual([m["id"] for m in saved], [1, 2, 3])
        self.assertEqual(len(self.repo.list(Collection.MOODS)), 3)

    def test_get_missing_returns_none(self):
        self.assertIsNone(self.repo.get(Collection.MOODS, 42))

    def test_find_matches_every_condition(self):
        self.add_mood(patient_id=1, day="2026-11-09")
        self.add_mood(patient_id=1, day="2026-11-10")
        self.add_mood(patient_id=2, day="2026-11-10")
        found = self.repo.find(Collection.MOODS, patient_id=1, date="2026-11-10")
        self.assertEqual([m["id"] for m in found], [2])
        self.assertEqual(self.repo.find_one(Collection.MOODS, patient_id=2)["id"], 3)
        self.assertIsNone(self.repo.find_one(Collection.MOODS, patient_id=3))

    def test_list_and_find_keep_insertion_order(self):
        days = ["2026-11-12", "2026-11-10", "2026-11-11"]
        for day in days:
            self.add_mood(day=day)
        self.assertEqual([m["date"] for m in self.repo.list(Collection.MOODS)], days)
        self.assertEqual([m["date"] for m in self.repo.find(Collection.MOODS, patient_id=1)], days)

    def test_update_replaces_the_record(self):
        saved = self.add_mood(level=3)
        saved["level"] = 5
        self.assertEqual(self.repo.update(Collection.MOODS, saved)["level"], 5)
        self.assertEqual(self.repo.get(Collection.MOODS, saved["id"])["level"], 5)

    def test_update_missing_raises_not_found(self):
        with self.assertRaises(NotFound):
            self.repo.update(Collection.MOODS, {"id": 7, "level": 1})

    def test_delete_and_delete_missing(self):
        saved = self.add_mood()
        self.repo.delete(Collection.MOODS, saved["id"])
        self.assertEqual(self.repo.list(Collection.MOODS), [])
        with self.assertRaises(NotFound):
            self.repo.delete(Collection.MOODS, saved["id"])

    def test_ids_are_never_reused(self):
        self.add_mood(day="2026-11-09")
        last = self.add_mood(day="2026-11-10")
        self.repo.delete(Collection.MOODS, last["id"])
        self.assertEqual(self.add_mood(day="2026-11-11")["id"], last["id"] + 1)

    def test_changing_a_returned_dict_does_not_change_the_file(self):
        saved = self.repo.add(Collection.USERS, {"username": "x", "conditions": ["Stress"]})
        saved["conditions"].append("Phobia")
        self.repo.list(Collection.USERS)[0]["username"] = "changed"
        stored = self.repo.get(Collection.USERS, saved["id"])
        self.assertEqual((stored["username"], stored["conditions"]), ("x", ["Stress"]))

    def test_unknown_collection_is_a_programming_error(self):
        with self.assertRaises(ValueError):
            self.repo.list("mood")

    def test_delete_where_needs_a_condition(self):
        self.add_mood()
        with self.assertRaises(ValueError):
            self.repo.delete_where(Collection.MOODS)
        self.assertEqual(len(self.repo.list(Collection.MOODS)), 1)

    # ---- special operations
    def test_get_user_by_username_ignores_case_and_spaces(self):
        self.repo.add(Collection.USERS, {"username": "patient1", "role": Role.PATIENT})
        self.assertEqual(self.repo.get_user_by_username("  PATIENT1 ")["username"], "patient1")
        self.assertIsNone(self.repo.get_user_by_username("patient9"))

    def test_cascade_delete_of_a_patient(self):
        _, alice, bob = self.add_people()
        counts = self.repo.delete_user_cascade(alice["id"])
        self.assertEqual(counts, {"appointments": 1, "moods": 1, "journals": 1, "patients_unallocated": 0})
        self.assertIsNone(self.repo.get(Collection.USERS, alice["id"]))
        for collection in (Collection.APPOINTMENTS, Collection.MOODS, Collection.JOURNALS):
            self.assertEqual(self.repo.find(collection, patient_id=alice["id"]), [])
            self.assertEqual(len(self.repo.find(collection, patient_id=bob["id"])), 1)

    def test_cascade_delete_of_an_mhwp(self):
        mhwp, alice, _ = self.add_people()
        counts = self.repo.delete_user_cascade(mhwp["id"])
        self.assertEqual((counts["appointments"], counts["patients_unallocated"]), (2, 2))
        self.assertIsNone(self.repo.get(Collection.USERS, alice["id"])["mhwp_id"])
        self.assertEqual(len(self.repo.list(Collection.MOODS)), 2)   # patients keep their own data

    def test_cascade_delete_of_a_missing_user(self):
        with self.assertRaises(NotFound):
            self.repo.delete_user_cascade(99)

    # ---- the files themselves
    def test_data_survives_a_restart(self):
        self.add_mood(level=5)
        again = Repository(self.folder)
        self.assertEqual(again.list(Collection.MOODS)[0]["level"], 5)
        self.assertEqual(again.add(Collection.MOODS, {"level": 1})["id"], 2)

    def test_file_layout(self):
        self.repo.add(Collection.USERS, {"username": "patient1", "role": Role.PATIENT})
        with open(self.folder / "users.json", encoding="utf-8") as file:
            data = json.load(file)
        self.assertEqual(data["next_id"], 2)
        self.assertEqual(list(data["items"][0])[0], "id")   # id first, easy to read

    def test_no_temporary_file_is_left_behind(self):
        self.add_mood()
        self.assertEqual([p.name for p in self.folder.iterdir()], ["moods.json"])

    def test_non_ascii_text_round_trips(self):
        self.repo.add(Collection.USERS, {"username": "patient6", "first_name": "Chloé"})
        self.assertEqual(Repository(self.folder).list(Collection.USERS)[0]["first_name"], "Chloé")

    def test_a_damaged_file_raises_data_file_error(self):
        for text in ("{not json", "[1, 2, 3]", '{"next_id": 1}'):
            (self.folder / "moods.json").write_text(text, encoding="utf-8")
            with self.subTest(text=text), self.assertRaises(DataFileError) as caught:
                self.repo.list(Collection.MOODS)
            self.assertIn("--reset", str(caught.exception))

    def test_clear_deletes_every_file(self):
        self.add_people()
        self.repo.clear()
        self.assertEqual(list(self.folder.iterdir()), [])
        for collection in Collection.ALL:
            self.assertEqual(self.repo.list(collection), [])
