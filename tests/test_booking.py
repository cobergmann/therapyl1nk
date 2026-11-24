import tempfile
import unittest

from app.storage.repository import Repository
from app.storage.seed import create_demo_data
from app.models.appointment import Appointment


class TestBooking(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.repo = Repository(self.temp_dir.name)
        create_demo_data(self.repo)

        appointment = Appointment(
            patient_id=5,
            mhwp_id=2,
            start="2026-11-23T10:00:00",
            end="2026-11-23T11:00:00",
            status="REQUESTED"
        )

        self.repo.add("appointments", appointment.to_dict())