"""Booking screens (P4): P-e for patients, M-a and M-b for MHWPs.

patient_menu.py and mhwp_menu.py only list these functions. Emails are sent by
BookingService (which calls EmailService), never from here.
Every action has the signature action(session, s).
"""


def action_patient_appointments(session, s) -> None:
    """P-e (patient menu option 5). A sub-menu (prompts.run_menu):
      1 Book an appointment - week view of the patient's MHWP
        (calendar_view.render_week), pick a free slot (calendar_view.pick_slot;
        "next"/"prev" change week), confirm (ask_yes_no, default yes), then s.booking.request(...)
      2 My appointments (cancel) - list s.booking.for_patient(...), pick one,
        confirm (ask_yes_no, default no), then s.booking.cancel(...)
    A patient without an MHWP gets an [i] message instead of the calendar."""
    raise NotImplementedError("P4: book / cancel (P-e)")


def action_calendar(session, s) -> None:
    """M-a (MHWP menu option 1): this MHWP's week, requested and confirmed
    appointments shown differently; n / p change week, b goes back."""
    raise NotImplementedError("P4: calendar (M-a)")


def action_manage_requests(session, s) -> None:
    """M-b (MHWP menu option 2): list pending and upcoming appointments, pick
    one, then c = confirm or x = cancel (optional reason), e.g.
    prompts.ask("What now", answers="c = confirm, x = cancel") shows
    "What now [c = confirm, x = cancel, b = back, q = log out]: ". Show what
    the email step reported (sent, or saved to data/outbox/)."""
    raise NotImplementedError("P4: confirm / cancel (M-b)")
