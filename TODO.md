# TODO - who does what next

Everything below already exists as a stub: the function is there, its docstring
says exactly what it must do, and its body is `raise NotImplementedError`. In the
app, an unwritten option shows "Coming soon".

**How to work through your list**

1. Read `schema.md` first (data shapes, conventions, who owns which file).
2. Open your files, read the docstrings, and replace each `raise NotImplementedError`
   with real code. Only edit your own files; shared files (`constants.py`,
   `dates.py`, `errors.py`, `services/base.py`, `schema.md`) change through a PR.
3. Delete the `@todo("Px")` line above your tests and run them:
   `python -m unittest discover -s tests -t .`
   A test you switched on that fails is either a bug or a wrong test. Fix whichever
   is wrong; the tests are a starting point, not a contract.
4. Tick the boxes below in the same PR.

**Live status** (always up to date, unlike this file):

```
python -m unittest discover -s tests -t . -v 2>&1 | grep "not implemented yet (P3)"   # your skipped tests
grep -rn "NotImplementedError" app          # every unwritten function (Windows: findstr /s /n "NotImplementedError" app\*.py)
```

Order that helps everyone: **P2's validators first**. P1's A-b, P3's profile and
mood, and P6's conditions all call them.

---

## P1 - foundation and user lifecycle (done)

Done: storage, demo data, login/logout, A-b edit user, A-c delete user,
`--check`, `--reset`, logging.

- [ ] When P2's validators are in: delete the stand-in validators in `tests/test_users.py`
- [ ] Keep `schema.md` and the seed data in step
- [ ] Wrap-up: custodian of `schema.md` and the seed data

## P2 - data integrity, input helpers, A-a, A-d

- [ ] `app/utils/validators.py`: `validate_name`, `validate_email`, `validate_mood_level`,
      `validate_conditions`, `validate_text` (**first**: others are waiting for these)
- [ ] `app/cli/prompts.py`: `ask_date`, `ask_multi_choice`, `ask_multiline`, `show_table`
- [ ] `app/services/admin.py`: `AdminService.list_patients`, `list_mhwps`,
      `allocate` (A-a), `set_disabled` (A-d)
- [ ] `app/cli/admin_menu.py`: `action_allocate`, `action_toggle_disabled`

Tests to switch on: `test_validators.py` (10), `test_prompts.py` (4), `test_admin.py` (8),
`test_users.py::test_with_the_real_validators` (1). **23 in total.**
Wrap-up: assemble the README.

## P3 - patient: P-a, P-b, P-c, P-d

- [ ] `app/services/patient.py`: `update_profile` (P-a), `mood_today`, `log_mood` (P-b),
      `list_moods`, `add_journal` (P-c), `list_journals`, `my_mhwp`
- [ ] `app/services/resources.py`: `all`, `search` (P-d), `open`
- [ ] `app/cli/patient_menu.py`: `action_profile`, `action_log_mood`, `action_journal`,
      `action_resources`
- [ ] `resources/meditations.json` (empty now): at least 10 resources with source URLs,
      shaped as in `schema.md` section 3, with tags only from `constants.RESOURCE_TAGS`

Tests to switch on: `test_patient.py` (10), `test_resources.py` (6). **16 in total.**
Wrap-up: packaging and the clean-machine test.

## P4 - booking: P-e, M-a, M-b

- [ ] `app/services/booking.py`: `week_slots` (M-a), `request` (P-e), `confirm` (M-b),
      `cancel`, `for_patient`, `for_mhwp`, `pending_for_mhwp`, `_check_conflict`
- [ ] `app/cli/calendar_view.py`: `render_week`, `pick_slot`
- [ ] `app/cli/booking_menu.py`: `action_patient_appointments`, `action_calendar`,
      `action_manage_requests`
- [ ] `tests/acceptance_checklist.md` (empty now): one line per feature, ticked by a
      non-author on another machine

Tests to switch on: `test_booking.py` (13), `test_calendar_view.py` (5). **18 in total.**
Emails: `EmailService.notify_appointment` is a temporary mock until P6 is done,
so confirm and cancel already work end to end.
Wrap-up: run the acceptance rounds.

## P5 - statistics and charts: M-e, A-e

Needs pandas: `python -m pip install numpy pandas` (or use a `.venv`).

- [ ] `app/services/analytics.py`: `mood_frame`, `weekly_mean`, `rolling_mean`,
      `low_streak`, `trend`, `AnalyticsService.patient_summary`, `dashboard` (M-e),
      `admin_summary` (A-e)
- [ ] `app/cli/charts.py`: `write_html_chart`
- [ ] `app/cli/dashboard_menu.py`: `action_dashboard`, `action_admin_summary`

Tests to switch on: `test_analytics.py` (8), `test_charts.py` (2). **10 in total.**
Wrap-up: edit the video.

## P6 - records and email: M-c, M-d, P-f

- [ ] `app/services/mhwp.py`: `my_patients`, `set_conditions` (M-d), `add_note` (M-c), `record`
- [ ] `app/services/email.py`: `send` (P-f), `_send_smtp`, `_write_outbox`
- [ ] `app/services/email.py`: replace the **MOCK** in `notify_appointment`
- [ ] `app/cli/records_menu.py`: `action_patient_records`
- [ ] `config.example.json`: the keys are a proposal; they are yours to change

Tests to switch on: `test_mhwp.py` (8), `test_email.py` (3). **11 in total.**
Wrap-up: the email setup guide and the demo accounts.

---

## Menu screens have no tests yet

The `action_...` functions in the menu files have no tests, because the exact
keystrokes depend on how each owner designs the screen. After writing a screen,
add one or two tests for it; `TestUsersMenu` in `tests/test_users.py` shows how
(fake keyboard input, then check what was saved). The acceptance checklist
covers the rest.

## Still to decide as a group

- [ ] Disabled users: view only (current behaviour) or only "Log out"? The brief says
      "can login/logout but no change can be made. All features are disabled."
- [ ] Extra features: the empty files `models/assessment.py`, `services/assessment.py`,
      `services/export.py`, `services/messages.py`, `resources/questionnaires.json`,
      `tests/test_assessment.py`. Choose at the week-2 review; delete the unused ones
      before submission.
- [ ] Confirm the lab's Python version and add it to `.github/workflows/tests.yml`.
