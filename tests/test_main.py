"""P1: main.py - first run, --check and --reset (always in a temporary data folder)."""

import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

import main
from app.storage.repository import Repository
from app.utils.constants import Collection
from tests.base import temp_repo


class MainTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = temp_repo(self).data_dir
        for patcher in (mock.patch.object(main, "DATA_DIR", self.folder),
                        mock.patch.object(main, "setup_logging")):
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_main(self, *args, lines=()):
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=list(lines)), redirect_stdout(out):
            code = main.main(list(args))
        return code, out.getvalue()

    def user_count(self) -> int:
        return len(Repository(self.folder).list(Collection.USERS))


class TestStartUp(MainTestCase):
    def test_first_run_creates_the_demo_data(self):
        code, out = self.run_main(lines=["q"])
        self.assertEqual(code, 0)
        self.assertIn("First run", out)
        self.assertEqual(self.user_count(), 12)

    def test_a_damaged_file_gives_a_message_at_start_up_not_a_traceback(self):
        self.run_main(lines=["q"])   # first run creates the data
        for name in ("moods.json", "users.json"):
            with self.subTest(file=name):
                (self.folder / name).write_text("garbage", encoding="utf-8")
                code, out = self.run_main(lines=["q"])
                self.assertEqual(code, 1)
                self.assertIn(name, out)
                self.assertIn("--reset", out)


class TestCheck(MainTestCase):
    def test_check_reports_the_environment(self):
        code, out = self.run_main("--check")
        for text in ("Python", "numpy", "pandas", "Data"):
            self.assertIn(text, out)
        self.assertIn(code, (0, 1))   # 1 when NumPy or Pandas is missing

    def test_check_finds_a_damaged_file(self):
        (self.folder / "moods.json").write_text("{oops", encoding="utf-8")
        code, out = self.run_main("--check")
        self.assertEqual(code, 1)
        self.assertIn("damaged", out)


class TestReset(MainTestCase):
    def test_reset_asks_first(self):
        code, out = self.run_main("--reset", lines=["n"])
        self.assertEqual(code, 0)
        self.assertIn("Nothing was changed", out)
        self.assertFalse((self.folder / "users.json").exists())

    def test_reset_repairs_damaged_data(self):
        (self.folder / "users.json").write_text("garbage", encoding="utf-8")
        code, _ = self.run_main("--reset", lines=["y"])
        self.assertEqual((code, self.user_count()), (0, 12))
