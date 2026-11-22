
from datetime import date
from types import SimpleNamespace

from app.storage.repository import Repository
from app.services.booking import BookingService

repo = Repository("data")

# Simulate Alice (patient ID 5) being logged in
session = SimpleNamespace(
    user=SimpleNamespace(id=5, role="patient")
)

booking = BookingService(repo, session)

slots = booking.week_slots(2, date(2026, 11, 23))

print("Total slots:", len(slots))

for slot in slots:
    print(slot.start, slot.status, slot.appointment_id, slot.mine)

patient_appointments = booking.for_patient(5)

print("Total appointments:", len(patient_appointments))

for appointment in patient_appointments:
    print(appointment.id, appointment.status, appointment.start)


print("\n--- TEST FOR_MHWP ---")

all_appointments = booking.for_mhwp(2)
print("All Ben's appointments:", len(all_appointments))

confirmed = booking.for_mhwp(2, statuses=["CONFIRMED"])
print("Confirmed appointments:", len(confirmed))

for appointment in confirmed:
    print(appointment.id, appointment.status)


print("\n--- TEST PENDING_FOR_MHWP ---")

pending = booking.pending_for_mhwp(2)

print("Pending appointments:", len(pending))

for appointment in pending:
    print(appointment.id, appointment.status, appointment.start)


from datetime import datetime

print("\n--- TEST CHECK_CONFLICT ---")

# Existing appointment: Ben, November 23, 10:00–11:00
try:
    booking._check_conflict(2, datetime(2026, 11, 23, 10, 30))
    print("No conflict")
except ValueError as error:
    print("Conflict detected:", error)

# Available slot: Ben, November 23, 11:00–12:00
try:
    booking._check_conflict(2, datetime(2026, 11, 23, 11, 0))
    print("No conflict")
except ValueError as error:
    print("Conflict detected:", error)


print("\n--- TEST CONFIRM ---")

from app.models.appointment import Appointment

# Create a temporary requested appointment for Ben
test_appointment = Appointment(
    patient_id=5,
    mhwp_id=2,
    start="2026-12-15T10:00:00",
    end="2026-12-15T11:00:00",
    status="REQUESTED"
)

test_id = repo.add("appointments", test_appointment.to_dict())

# Create a BookingService session for Ben (MHWP ID 2)
ben_session = SimpleNamespace(
    user=SimpleNamespace(id=2, role="mhwp")
)
ben_booking = BookingService(repo, ben_session)

try:
    confirmed = ben_booking.confirm(test_id)

    print("Appointment ID:", confirmed.id)
    print("Status returned:", confirmed.status)

    saved = repo.get("appointments", test_id)
    print("Status saved in JSON:", saved["status"])

finally:
    repo.delete("appointments", test_id)
    print("Temporary test appointment removed.")


print("\n--- TEST CONFIRM: INVALID CASES ---")

# TEST 1: Appointment does not exist
try:
    ben_booking.confirm(99999)
    print("TEST 1 FAILED: Nonexistent appointment was accepted")
except ValueError as error:
    print("TEST 1 PASSED:", error)


# TEST 2: A patient tries to confirm an appointment
patient_session = SimpleNamespace(
    user=SimpleNamespace(id=5, role="patient")
)
patient_booking = BookingService(repo, patient_session)

try:
    patient_booking.confirm(1)
    print("TEST 2 FAILED: Patient was allowed to confirm")
except PermissionError as error:
    print("TEST 2 PASSED:", error)


# TEST 3: Ben tries to confirm an appointment belonging to Priya
# Appointment 5 belongs to MHWP ID 3 (Priya)
try:
    ben_booking.confirm(5)
    print("TEST 3 FAILED: Ben confirmed another MHWP's appointment")
except PermissionError as error:
    print("TEST 3 PASSED:", error)


# TEST 4: Ben tries to confirm an already confirmed appointment
# Appointment 2 is already CONFIRMED
try:
    ben_booking.confirm(2)
    print("TEST 4 FAILED: Already confirmed appointment was accepted")
except ValueError as error:
    print("TEST 4 PASSED:", error)


# TEST 5: Ben tries to confirm a cancelled appointment
# Appointment 3 is CANCELLED
try:
    ben_booking.confirm(3)
    print("TEST 5 FAILED: Cancelled appointment was confirmed")
except ValueError as error:
    print("TEST 5 PASSED:", error)



print("\n--- TEST CANCEL ---")

# Use the existing repo, BookingService and SimpleNamespace imports.

# Create a temporary appointment
test_appointment = Appointment(
    patient_id=5,
    mhwp_id=2,
    start="2026-12-16T10:00:00",
    end="2026-12-16T11:00:00",
    status="CONFIRMED"
)

test_id = repo.add("appointments", test_appointment.to_dict())

try:
    # TEST 1: Alice cancels her confirmed appointment
    alice_session = SimpleNamespace(
        user=SimpleNamespace(id=5, role="patient")
    )
    alice_booking = BookingService(repo, alice_session)

    cancelled = alice_booking.cancel(test_id, "Cannot attend")

    saved = repo.get("appointments", test_id)

    assert cancelled.status == "CANCELLED"
    assert saved["status"] == "CANCELLED"
    assert saved["cancelled_by"] == 5
    assert saved["reason"] == "Cannot attend"
    print("TEST 1 PASSED: Appointment cancelled and saved correctly")

    # TEST 2: Alice tries to cancel the same appointment twice
    try:
        alice_booking.cancel(test_id)
        print("TEST 2 FAILED: Double cancellation was allowed")
    except ValueError:
        print("TEST 2 PASSED: Double cancellation rejected")

    # TEST 3: Another patient tries to cancel Alice's appointment
    other_session = SimpleNamespace(
        user=SimpleNamespace(id=6, role="patient")
    )
    other_booking = BookingService(repo, other_session)

    try:
        other_booking.cancel(test_id)
        print("TEST 3 FAILED: Unauthorized cancellation was allowed")
    except PermissionError:
        print("TEST 3 PASSED: Unauthorized cancellation rejected")

    # TEST 4: Canceled slot should be available again
    alice_booking._check_conflict(
        2, datetime(2026, 12, 16, 10, 0)
    )
    print("TEST 4 PASSED: Cancelled slot is available again")

finally:
    repo.delete("appointments", test_id)
    print("Temporary test appointment removed.")



print("\n--- TEST REQUEST ---")

from datetime import datetime

# Alice (patient ID 5) is already our logged-in user.
# Ben (MHWP ID 2) is her assigned professional.

test_start = datetime(2026, 12, 20, 10, 0)
test_id = None

try:
    # TEST 1: Create a new appointment
    appointment = booking.request(2, test_start)
    test_id = appointment.id

    print("TEST 1 - Appointment ID:", appointment.id)
    print("TEST 1 - Status:", appointment.status)

    # Verify the new appointment was saved
    saved = repo.get("appointments", test_id)

    assert saved is not None
    assert appointment.id == saved["id"]
    assert saved["patient_id"] == 5
    assert saved["mhwp_id"] == 2
    assert saved["status"] == "REQUESTED"

    print("TEST 1 PASSED: Appointment created and saved correctly")

    # TEST 2: Try booking the same slot again
    try:
        booking.request(2, test_start)
        print("TEST 2 FAILED: Double booking was allowed")
    except ValueError:
        print("TEST 2 PASSED: Double booking rejected")

    # TEST 3: Alice tries booking another professional
    try:
        booking.request(3, datetime(2026, 12, 20, 11, 0))
        print("TEST 3 FAILED: Wrong MHWP was accepted")
    except PermissionError:
        print("TEST 3 PASSED: Wrong MHWP rejected")

    # TEST 4: Alice tries booking outside working hours
    try:
        booking.request(2, datetime(2026, 12, 20, 18, 0))
        print("TEST 4 FAILED: Outside-hours booking was accepted")
    except ValueError:
        print("TEST 4 PASSED: Outside-hours booking rejected")

finally:
    # Remove the temporary appointment without modifying demo data
    if test_id is not None:
        repo.delete("appointments", test_id)
        print("Temporary test appointment removed.")



print("\n--- TEST RESCHEDULE ---")

from datetime import datetime

# Alice (patient 5) is assigned to Ben (MHWP 2).
alice_session = SimpleNamespace(
    user=SimpleNamespace(id=5, role="patient")
)
alice_booking = BookingService(repo, alice_session)

# Create a temporary original appointment
original = Appointment(
    patient_id=5,
    mhwp_id=2,
    start="2026-12-17T10:00:00",
    end="2026-12-17T11:00:00",
    status="CONFIRMED"
)

original_id = repo.add("appointments", original.to_dict())
new_id = None

try:
    # TEST 1: Alice reschedules her appointment
    new_start = datetime(2026, 12, 18, 11, 0)
    rescheduled = alice_booking.reschedule(original_id, new_start)
    new_id = rescheduled.id

    old_saved = repo.get("appointments", original_id)
    new_saved = repo.get("appointments", new_id)

    assert old_saved["status"] == "CANCELLED"
    assert old_saved["cancelled_by"] == 5
    assert old_saved["reason"] == "Rescheduled"

    assert new_saved["status"] == "REQUESTED"
    assert new_saved["start"] == "2026-12-18T11:00:00"
    assert new_saved["patient_id"] == 5
    assert new_saved["mhwp_id"] == 2
    assert new_id != original_id

    print("TEST 1 PASSED: Old appointment cancelled, new appointment created")
    print("Original ID:", original_id, "| New ID:", new_id)

    # TEST 2: The old appointment cannot be rescheduled again
    try:
        alice_booking.reschedule(
            original_id, datetime(2026, 12, 19, 10, 0)
        )
        print("TEST 2 FAILED: Cancelled appointment was rescheduled")
    except ValueError:
        print("TEST 2 PASSED: Cancelled appointment rejected")

    # TEST 3: Another patient cannot reschedule Alice's appointment
    other_session = SimpleNamespace(
        user=SimpleNamespace(id=6, role="patient")
    )
    other_booking = BookingService(repo, other_session)

    try:
        other_booking.reschedule(
            new_id, datetime(2026, 12, 19, 11, 0)
        )
        print("TEST 3 FAILED: Unauthorized rescheduling allowed")
    except PermissionError:
        print("TEST 3 PASSED: Unauthorized rescheduling rejected")

    # TEST 4: Cannot reschedule to an occupied time
    try:
        alice_booking.reschedule(
            new_id, datetime(2026, 11, 23, 10, 0)
        )
        print("TEST 4 FAILED: Invalid rescheduling allowed")
    except ValueError:
        print("TEST 4 PASSED: Invalid rescheduling rejected")

    # TEST 5: Old appointment's time is available again
    alice_booking._check_conflict(
        2, datetime(2026, 12, 17, 10, 0)
    )
    print("TEST 5 PASSED: Original time slot is available again")

finally:
    # Clean up both temporary appointments
    if new_id is not None and repo.get("appointments", new_id) is not None:
        repo.delete("appointments", new_id)

    if repo.get("appointments", original_id) is not None:
        repo.delete("appointments", original_id)

    print("Temporary test appointments removed.")



print("\n--- TEST UPCOMING ---")

from datetime import datetime, timedelta

# Reuse repo, BookingService, SimpleNamespace and Appointment
# from our earlier tests.

alice_session = SimpleNamespace(
    user=SimpleNamespace(id=5, role="patient")
)
ben_session = SimpleNamespace(
    user=SimpleNamespace(id=2, role="mhwp")
)
omar_session = SimpleNamespace(
    user=SimpleNamespace(id=6, role="patient")
)

alice_booking = BookingService(repo, alice_session)
ben_booking = BookingService(repo, ben_session)
omar_booking = BookingService(repo, omar_session)

# Use future times relative to now.
now = datetime.now()
start_soon = now + timedelta(hours=2)
start_later = now + timedelta(hours=48)

test_ids = []

try:
    # Alice's appointment in 2 hours
    appt1 = Appointment(
        patient_id=5,
        mhwp_id=2,
        start=start_soon.isoformat(),
        end=(start_soon + timedelta(hours=1)).isoformat(),
        status="CONFIRMED"
    )
    id1 = repo.add("appointments", appt1.to_dict())
    test_ids.append(id1)

    # Omar's appointment in 2 hours, same MHWP
    appt2 = Appointment(
        patient_id=6,
        mhwp_id=2,
        start=start_soon.isoformat(),
        end=(start_soon + timedelta(hours=1)).isoformat(),
        status="REQUESTED"
    )
    id2 = repo.add("appointments", appt2.to_dict())
    test_ids.append(id2)

    # Alice's appointment in 48 hours
    appt3 = Appointment(
        patient_id=5,
        mhwp_id=2,
        start=start_later.isoformat(),
        end=(start_later + timedelta(hours=1)).isoformat(),
        status="CONFIRMED"
    )
    id3 = repo.add("appointments", appt3.to_dict())
    test_ids.append(id3)

    # Alice's cancelled appointment in 2 hours
    appt4 = Appointment(
        patient_id=5,
        mhwp_id=2,
        start=start_soon.isoformat(),
        end=(start_soon + timedelta(hours=1)).isoformat(),
        status="CANCELLED"
    )
    id4 = repo.add("appointments", appt4.to_dict())
    test_ids.append(id4)

    # TEST 1: Alice sees her appointment in the next 24 hours
    alice_upcoming = alice_booking.upcoming(24)
    alice_ids = [appt.id for appt in alice_upcoming]

    assert id1 in alice_ids
    assert id2 not in alice_ids
    assert id3 not in alice_ids
    assert id4 not in alice_ids
    print("TEST 1 PASSED: Patient filtering works")

    # TEST 2: Ben sees appointments belonging to both patients
    ben_upcoming = ben_booking.upcoming(24)
    ben_ids = [appt.id for appt in ben_upcoming]

    assert id1 in ben_ids
    assert id2 in ben_ids
    assert id3 not in ben_ids
    assert id4 not in ben_ids
    print("TEST 2 PASSED: MHWP filtering works")

    # TEST 3: A short window excludes appointments 2 hours away
    alice_short = alice_booking.upcoming(1)
    short_ids = [appt.id for appt in alice_short]

    assert id1 not in short_ids
    print("TEST 3 PASSED: Time window filtering works")

    # TEST 4: A longer window includes the appointment in 48 hours
    alice_long = alice_booking.upcoming(72)
    long_ids = [appt.id for appt in alice_long]

    assert id3 in long_ids
    print("TEST 4 PASSED: Longer time window works")

    # TEST 5: Unauthenticated user cannot see appointments
    no_user_session = SimpleNamespace(user=None)
    no_user_booking = BookingService(repo, no_user_session)

    try:
        no_user_booking.upcoming()
        print("TEST 5 FAILED: Unauthenticated access allowed")
    except PermissionError:
        print("TEST 5 PASSED: Unauthenticated access rejected")

finally:
    for test_id in test_ids:
        if repo.get("appointments", test_id) is not None:
            repo.delete("appointments", test_id)

    print("Temporary test appointments removed.")

