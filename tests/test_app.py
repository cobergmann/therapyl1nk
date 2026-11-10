"""Skeleton definition of done: every role logs in, reaches its own menu and logs out."""

import io
from contextlib import redirect_stdout
from unittest import mock

from app.cli import app as cli_app
from app.cli.app import Services, build_services
from app.utils.errors import DataFileError
from tests.base import ServiceTestCase


class TestApplicationLoop(ServiceTestCase):
    def run_app(self, *lines) -> str:
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=list(lines)), redirect_stdout(out):
            cli_app.run(self.repo, self.data_dir)
        return out.getvalue()

    def test_each_role_reaches_its_own_menu_and_logs_out(self):
        for username, menu in (("admin", "ADMIN MENU"), ("mhwp1", "MHWP MENU"),
                               ("patient1", "PATIENT MENU")):
            with self.subTest(username=username):
                out = self.run_app(username, "", "q", "q")   # q logs out, then q quits
                self.assertIn("Welcome back", out)
                self.assertIn(menu, out)
                self.assertIn("You have been logged out", out)
                self.assertTrue(out.rstrip().endswith("Bye."))

    def test_a_wrong_password_asks_again(self):
        out = self.run_app("patient1", "secret", "patient1", "", "q", "q")
        self.assertIn("Wrong username or password", out)
        self.assertIn("PATIENT MENU", out)

    def test_q_inside_a_question_logs_out(self):
        out = self.run_app("admin", "", "4", "q", "q")   # Delete a user -> q at "which user?"
        self.assertIn("You have been logged out", out)
        self.assertTrue(out.rstrip().endswith("Bye."))
        self.assertEqual(len(self.repo.list("users")), 12)

    def test_every_prompt_follows_the_format(self):
        lines = ["admin", "", "b",            # b at the main menu
                 "4", "11", "n",              # Delete a user: patient8, then no
                 "4", "11", "y", "",          # again: yes, then Enter = cancel
                 "2", "4", "", "", "", "",    # Edit patient1, keep every value
                 "q", "q"]                    # log out, quit
        with mock.patch("builtins.input", side_effect=lines) as keyboard, redirect_stdout(io.StringIO()):
            cli_app.run(self.repo, self.data_dir)
        shown = [call.args[0] for call in keyboard.call_args_list]
        self.assertEqual(len(shown), len(lines))
        for prompt in shown:
            with self.subTest(prompt=prompt):
                self.assertRegex(prompt, r"^\S.* \[[^\]]+\]: $")   # "question [keys]: "

    def test_b_at_the_main_menu_does_not_log_out(self):
        out = self.run_app("admin", "", "b", "q", "q")
        self.assertIn("This is the main menu", out)
        self.assertEqual(out.count("You have been logged out"), 1)

    def test_a_disabled_user_is_told_at_login(self):
        self.set_disabled("patient3")
        self.assertIn("disabled by the administrator", self.run_app("patient3", "", "q", "q"))

    def test_ctrl_c_and_end_of_input_exit_cleanly(self):
        for stop in (KeyboardInterrupt(), EOFError()):
            with self.subTest(stop=type(stop).__name__):
                self.assertTrue(self.run_app("admin", "", stop).rstrip().endswith("Bye."))

    def test_damaged_data_stops_with_a_message(self):
        damaged = DataFileError("The data file users.json is damaged and cannot be read.")
        with mock.patch.object(self.repo, "get_user_by_username", side_effect=damaged):
            self.assertIn("damaged", self.run_app("admin", ""))

    def test_build_services_creates_every_service(self):
        services = build_services(self.repo, self.login("admin"), self.data_dir)
        self.assertIsInstance(services, Services)
        for name in ("auth", "users", "admin", "patient", "resources", "email", "booking",
                     "mhwp", "analytics"):
            self.assertIsNotNone(getattr(services, name))
        self.assertIs(services.booking.email, services.email)
        self.assertEqual(services.data_dir, self.data_dir)
