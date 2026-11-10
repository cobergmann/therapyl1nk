"""Statistics screens (P5): M-e dashboard for MHWPs and the A-e admin summary.

mhwp_menu.py and admin_menu.py only list these functions.
Every action has the signature action(session, s).
"""


def action_dashboard(session, s) -> None:
    """M-e (MHWP menu option 4): a table from s.analytics.dashboard(session.user.id)
    (last mood, 7-day average, low streak, next appointment; None shows as "-"),
    then pick a patient to write their chart with charts.write_html_chart(...,
    s.data_dir / EXPORTS_DIR_NAME) and open it with webbrowser.open."""
    raise NotImplementedError("P5: dashboard (M-e)")


def action_admin_summary(session, s) -> None:
    """A-e (admin menu option 5): print s.analytics.admin_summary(): counts, the
    allocation table, confirmed bookings per MHWP this week, and the unallocated
    and disabled users."""
    raise NotImplementedError("P5: summary (A-e)")
