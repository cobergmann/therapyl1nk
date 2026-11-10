"""Patient record screens (P6): M-c (notes) and M-d (conditions).

mhwp_menu.py only lists this function. Every action has the signature action(session, s).
"""


def action_patient_records(session, s) -> None:
    """M-c / M-d (MHWP menu option 3): list s.mhwp.my_patients(), pick one, and
    show s.mhwp.record(id): contact details including the emergency contact,
    conditions, notes and recent moods. Then a sub-menu:
      1 Set conditions - prompts.ask_multi_choice over constants.CONDITIONS; map
        the returned indices to names before calling s.mhwp.set_conditions()
      2 Add a note - s.mhwp.add_note()
      0 Back"""
    raise NotImplementedError("P6: patient records (M-c, M-d)")
