"""P1: the Repository.

Every test uses the folder tests/test_data, which is deleted after each test,
so the real data/ folder is never touched.
"""

import os
import json
import unittest
from unittest import mock

from app.storage.repository import Repository
from app.utils.errors import DataFileError, NotFound

TEST_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_data")


class TestRepository(unittest.TestCase):
    def setUp(self):
        self.repo = Repository(TEST_FOLDER)

    def tearDown(self):
        self.repo.delete_all()
        os.rmdir(TEST_FOLDER)

    def add_mood(self, patient_id, date, level):
        return self.repo.add("moods", {"patient_id": patient_id, "date": date, "level": level})

    def test_add_gives_ids_1_2_3(self):
        self.assertEqual(self.add_mood(1, "2026-11-09", 3), 1)
        self.assertEqual(self.add_mood(1, "2026-11-10", 4), 2)
        self.assertEqual(self.add_mood(2, "2026-11-10", 5), 3)
        self.assertEqual(len(self.repo.get_all("moods")), 3)

    def test_get(self):
        self.add_mood(1, "2026-11-09", 3)
        self.assertEqual(self.repo.get("moods", 1)["level"], 3)
        self.assertEqual(self.repo.get("moods", 99), None)

    def test_find_matches_every_condition(self):
        self.add_mood(1, "2026-11-09", 3)
        self.add_mood(1, "2026-11-10", 4)
        self.add_mood(2, "2026-11-10", 5)
        found = self.repo.find("moods", patient_id=1, date="2026-11-10")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["level"], 4)

    def test_update(self):
        self.add_mood(1, "2026-11-09", 3)
        mood = self.repo.get("moods", 1)
        mood["level"] = 5
        self.repo.update("moods", mood)
        self.assertEqual(self.repo.get("moods", 1)["level"], 5)
        self.assertRaises(NotFound, self.repo.update, "moods", {"id": 99})

    def test_delete(self):
        self.add_mood(1, "2026-11-09", 3)
        self.repo.delete("moods", 1)
        self.assertEqual(self.repo.get_all("moods"), [])
        self.assertRaises(NotFound, self.repo.delete, "moods", 1)

    def test_data_is_still_there_after_a_restart(self):
        self.add_mood(1, "2026-11-09", 3)
        restarted = Repository(TEST_FOLDER)
        self.assertEqual(restarted.get("moods", 1)["date"], "2026-11-09")

    def test_get_user_by_username_ignores_capitals_and_spaces(self):
        self.repo.add("users", {"username": "patient1", "first_name": "Chloé"})
        user = self.repo.get_user_by_username("  PATIENT1 ")
        self.assertEqual(user["first_name"], "Chloé")
        self.assertEqual(self.repo.get_user_by_username("patient9"), None)

    def test_deleting_a_patient_deletes_their_records(self):
        mhwp_id = self.repo.add("users", {"username": "mhwp1", "role": "mhwp"})
        alice = self.repo.add("users", {"username": "patient1", "role": "patient", "mhwp_id": mhwp_id})
        omar = self.repo.add("users", {"username": "patient2", "role": "patient", "mhwp_id": mhwp_id})
        for patient_id in [alice, omar]:
            self.repo.add("appointments", {"patient_id": patient_id, "mhwp_id": mhwp_id})
            self.repo.add("moods", {"patient_id": patient_id, "level": 4})
            self.repo.add("journals", {"patient_id": patient_id, "text": "Hello"})
        self.repo.delete_user_and_records(alice)
        self.assertEqual(self.repo.get("users", alice), None)
        for collection in ["appointments", "moods", "journals"]:
            self.assertEqual(self.repo.find(collection, patient_id=alice), [])
            self.assertEqual(len(self.repo.find(collection, patient_id=omar)), 1)

    def test_deleting_an_mhwp_leaves_their_patients_without_one(self):
        mhwp_id = self.repo.add("users", {"username": "mhwp1", "role": "mhwp"})
        alice = self.repo.add("users", {"username": "patient1", "role": "patient", "mhwp_id": mhwp_id})
        self.repo.add("appointments", {"patient_id": alice, "mhwp_id": mhwp_id})
        self.repo.delete_user_and_records(mhwp_id)
        self.assertEqual(self.repo.get("users", alice)["mhwp_id"], None)
        self.assertEqual(self.repo.get_all("appointments"), [])
        self.assertRaises(NotFound, self.repo.delete_user_and_records, mhwp_id)

    def test_a_damaged_file_gives_a_clear_error(self):
        file = open(os.path.join(TEST_FOLDER, "moods.json"), "w")
        file.write("{this is not json")
        file.close()
        self.assertRaises(DataFileError, self.repo.get_all, "moods")

    def test_a_misspelt_collection_name_fails_loudly(self):
        self.assertRaises(ValueError, self.repo.get_all, "mood")

    def test_failed_write_preserves_saved_records(self):
        self.add_mood(1, "2026-11-09", 3)
        path = os.path.join(TEST_FOLDER, "moods.json")
        with open(path, "rb") as file:
            original = file.read()

        def partial_write(records, file, **kwargs):
            file.write("[")
            raise OSError("Write failed")

        with mock.patch("app.storage.repository.json.dump", side_effect=partial_write):
            self.assertRaises(DataFileError, self.add_mood, 1, "2026-11-10", 4)
        with open(path, "rb") as file:
            self.assertEqual(file.read(), original)
        self.assertFalse(os.path.exists(path + ".tmp"))
        self.assertEqual(self.repo.get_all("moods")[0]["level"], 3)

    def test_failed_replace_preserves_saved_records(self):
        self.add_mood(1, "2026-11-09", 3)
        with mock.patch("app.storage.repository.os.replace", side_effect=PermissionError):
            self.assertRaises(DataFileError, self.add_mood, 1, "2026-11-10", 4)
        self.assertEqual(len(self.repo.get_all("moods")), 1)
        self.assertFalse(os.path.exists(os.path.join(TEST_FOLDER, "moods.json.tmp")))

    def test_file_read_errors_are_data_errors(self):
        with mock.patch("builtins.open", side_effect=PermissionError):
            self.assertRaises(DataFileError, self.repo.get_all, "moods")

    def test_invalid_records_and_duplicate_ids_are_data_errors(self):
        cases = [[None], [{}], [{"id": True}], [{"id": 0}], [{"id": 1}, {"id": 1}]]
        for records in cases:
            with self.subTest(records=records):
                with open(os.path.join(TEST_FOLDER, "moods.json"), "w") as file:
                    json.dump(records, file)
                self.assertRaises(DataFileError, self.repo.get_all, "moods")

    def test_invalid_stored_username_is_a_data_error(self):
        self.repo.add("users", {"username": None})
        self.assertRaises(DataFileError, self.repo.get_user_by_username, "admin")

    def test_data_folder_creation_failure_is_a_data_error(self):
        with mock.patch("app.storage.repository.os.makedirs", side_effect=PermissionError):
            self.assertRaises(DataFileError, Repository, TEST_FOLDER)

    def test_delete_failure_is_a_data_error(self):
        self.add_mood(1, "2026-11-09", 3)
        with mock.patch("app.storage.repository.os.remove", side_effect=PermissionError):
            self.assertRaises(DataFileError, self.repo.delete_all)
