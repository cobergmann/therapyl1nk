"""P1 skeleton: JSON storage for lists of record dictionaries."""

COLLECTIONS = ["users", "appointments", "moods", "journals", "email_log"]


class Repository:
    """Manage the application's records in a data folder."""

    def __init__(self, data_folder):
        """Use the files in data_folder. The folder is created if it does not exist."""
        raise NotImplementedError

    def get_all(self, collection):
        """Every record in the collection (a list of dictionaries), in the order they were added."""
        raise NotImplementedError

    def get(self, collection, record_id):
        """The record with this id, or None if there is none."""
        raise NotImplementedError

    def find(self, collection, **conditions):
        """Every record whose fields have the given values, for example: repo.find("moods", patient_id=3, date="2026-11-09")"""
        raise NotImplementedError

    def add(self, collection, record):
        """Give the record a new id (one more than the biggest id so far), save it, and return the new id."""
        raise NotImplementedError

    def update(self, collection, record):
        """Replace the saved record that has the same id as record, and save."""
        raise NotImplementedError

    def delete(self, collection, record_id):
        """Remove the record with this id, and save."""
        raise NotImplementedError

    def get_user_by_username(self, username):
        """The user record with this username (capital letters and spaces around it do not matter), or None."""
        raise NotImplementedError

    def delete_user_and_records(self, user_id):
        """Delete a user and their records. For a patient: their appointments, moods and journals. For an MHWP: their appointments, and their patients get mhwp_id None."""
        raise NotImplementedError

    def delete_all(self):
        """Delete every data file (used by --reset)."""
        raise NotImplementedError
