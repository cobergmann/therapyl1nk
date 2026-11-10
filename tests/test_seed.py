"""P1: the demo data (storage/seed.py)."""

import re
import unittest
from collections import Counter
from datetime import timedelta

from app.storage.repository import Repository
from app.storage.seed import create_seed_data, ensure_seed_data, reset
from app.utils import dates
from app.utils.constants import (CONDITIONS, MOOD_MAX, MOOD_MIN, SLOT_MINUTES, WORK_DAYS, WORK_HOURS,
                                 Collection, Role, Status)
from tests.base import TODAY, temp_repo

# Letters (accents allowed), with single spaces, hyphens or apostrophes between them.
NAME_RULE = re.compile(r"^[^\W\d_]+(?:[ '-][^\W\d_]+)*$")


def check_calendar(test: unittest.TestCase, repo) -> None:
    """Every appointment is a valid slot with the patient's own MHWP, and no slot is double-booked."""
    taken = Counter()
    for appt in repo.list(Collection.APPOINTMENTS):
        start, end = dates.parse_datetime(appt["start"]), dates.parse_datetime(appt["end"])
        test.assertIn(start.weekday(), WORK_DAYS)
        test.assertTrue(WORK_HOURS[0] <= start.hour < WORK_HOURS[1])
        test.assertEqual((start.minute, start.second), (0, 0))
        test.assertEqual(end - start, timedelta(minutes=SLOT_MINUTES))
        test.assertIn(appt["status"], Status.ALL)
        test.assertEqual(repo.get(Collection.USERS, appt["patient_id"])["mhwp_id"], appt["mhwp_id"])
        if appt["status"] != Status.CANCELLED:
            taken[(appt["mhwp_id"], appt["start"])] += 1
    test.assertEqual(max(taken.values()), 1)


class TestSeedData(unittest.TestCase):
    def setUp(self):
        self.repo = temp_repo(self)
        create_seed_data(self.repo, today=TODAY)
        self.users = {user["username"]: user for user in self.repo.list(Collection.USERS)}

    def test_accounts_from_note_1_of_the_brief(self):
        expected = ["admin", "mhwp1", "mhwp2", "mhwp3"] + [f"patient{n}" for n in range(1, 9)]
        self.assertEqual(sorted(self.users), sorted(expected))
        self.assertTrue(all(user["password"] == "" for user in self.users.values()))
        self.assertEqual(self.users["admin"]["role"], Role.ADMIN)

    def test_names_emails_and_conditions_are_realistic(self):
        for user in self.users.values():
            with self.subTest(user=user["username"]):
                self.assertRegex(user["first_name"], NAME_RULE)
                self.assertRegex(user["last_name"], NAME_RULE)
                self.assertTrue(user["email"].endswith("@example.com"))
                self.assertTrue(set(user.get("conditions", [])) <= set(CONDITIONS))

    def test_allocations(self):
        mhwp_ids = {user["id"] for user in self.users.values() if user["role"] == Role.MHWP}
        for n in range(1, 8):
            self.assertIn(self.users[f"patient{n}"]["mhwp_id"], mhwp_ids)
        self.assertIsNone(self.users["patient8"]["mhwp_id"])

    def test_moods(self):
        moods = self.repo.list(Collection.MOODS)
        self.assertGreater(len(moods), 100)
        per_day = Counter((mood["patient_id"], mood["date"]) for mood in moods)
        self.assertEqual(max(per_day.values()), 1)   # one per patient per day
        first_day, today = dates.to_str(TODAY - timedelta(days=30)), dates.to_str(TODAY)
        for mood in moods:
            self.assertTrue(MOOD_MIN <= mood["level"] <= MOOD_MAX)
            self.assertTrue(first_day <= mood["date"] < today)   # today is left for the demo
        self.assertEqual(self.repo.find(Collection.MOODS, patient_id=self.users["patient8"]["id"]), [])

    def test_patient1_ends_with_a_low_streak(self):
        alice = self.repo.find(Collection.MOODS, patient_id=self.users["patient1"]["id"])
        last_three = sorted(alice, key=lambda mood: mood["date"])[-3:]
        self.assertTrue(all(mood["level"] <= 2 for mood in last_three))

    def test_appointments_follow_the_calendar_rules(self):
        check_calendar(self, self.repo)

    def test_there_is_something_to_demo_this_week(self):
        start, end = dates.week_bounds(TODAY)
        appointments = self.repo.list(Collection.APPOINTMENTS)
        confirmed = [a for a in appointments if a["status"] == Status.CONFIRMED
                     and start <= dates.parse_datetime(a["start"]) < end]
        waiting = [a for a in appointments if a["status"] == Status.REQUESTED
                   and dates.parse_datetime(a["start"]).date() > TODAY]
        self.assertGreaterEqual(len(confirmed), 3)
        self.assertGreaterEqual(len(waiting), 3)

    def test_the_same_date_gives_the_same_data(self):
        again = temp_repo(self)
        create_seed_data(again, today=TODAY)
        for collection in Collection.ALL:
            self.assertEqual(again.list(collection), self.repo.list(collection))

    def test_works_on_every_day_of_the_week(self):
        for offset in range(7):
            with self.subTest(day=dates.human(TODAY + timedelta(days=offset))):
                repo = temp_repo(self)
                create_seed_data(repo, today=TODAY + timedelta(days=offset))
                self.assertEqual(len(repo.list(Collection.APPOINTMENTS)), 18)
                check_calendar(self, repo)


class TestFirstRunAndReset(unittest.TestCase):
    def setUp(self):
        self.folder = temp_repo(self).data_dir

    def test_ensure_seed_data_seeds_only_once(self):
        repo = Repository(self.folder)
        self.assertTrue(ensure_seed_data(repo))
        self.assertFalse(ensure_seed_data(repo))
        self.assertEqual(len(repo.list(Collection.USERS)), 12)

    def test_reset_restores_the_demo_data(self):
        repo = Repository(self.folder)
        create_seed_data(repo, today=TODAY)
        repo.delete_user_cascade(repo.get_user_by_username("patient1")["id"])
        reset(self.folder, today=TODAY)
        fresh = temp_repo(self)
        create_seed_data(fresh, today=TODAY)
        for collection in Collection.ALL:
            self.assertEqual(Repository(self.folder).list(collection), fresh.list(collection))
