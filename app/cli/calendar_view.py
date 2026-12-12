from datetime import datetime, date, timedelta
from app.services.booking import BookingService, Slot
from app.cli import prompts
from app.utils.constants import WORK_DAYS, WORK_HOURS


def show_week(booking: BookingService, mhwp_id: int, week_start: date):
    while True:
        slots = booking.week_slots(mhwp_id, week_start)
        calendar = render_week(slots, week_start)
        print(calendar)
        print("R = Requested | C = Confirmed | P = Past | - = Free")
        if booking.user is not None and booking.user.role == "patient":
            print("* = Your appointment")
        print()


        choice = pick_slot(slots)
          
        
        if choice == "N":
            week_start += timedelta(days=7)

        elif choice == "P":
            week_start -= timedelta(days=7)

        elif choice in ("Q", "0"):
            return None

        else:
            return choice
          
          

def render_week(slots: list[Slot], week_start: date) -> str:
    """Render a week of slots as a table."""
    monday = week_start - timedelta(days=week_start.weekday())
    friday = monday + timedelta(days=WORK_DAYS[-1])

    title = f"      Week from {monday:%d.%m.%Y} to {friday:%d.%m.%Y}\n"

    calendar = "         M      T      W      T      F\n"

    symbols = []
    for slot in slots:
        if slot.status == "past":
            symbols.append("P")
        elif slot.status == "requested":
            symbols.append("R*" if slot.mine else "R")
        elif slot.status == "confirmed":
            symbols.append("C*" if slot.mine else "C")
        else:
            symbols.append("-")

    for hour in range(*WORK_HOURS):
        x = hour - WORK_HOURS[0]
        
        calendar += f"{hour:02d}:00  "

        for _ in WORK_DAYS:
            calendar += f"[{symbols[x]:^3}]  "
            x += WORK_HOURS[1] - WORK_HOURS[0]

        calendar += "\n"

    return title + calendar


def pick_slot(slots: list[Slot]):
    while True:

        try:
            user_date = prompts.ask_text(
                "Enter appointment date (DD.MM.YYYY), "
                "N = Next week, P = Previous week, Q or 0 = Back: "
            ).strip()
        except prompts.Back:
            return "Q"

        if user_date.upper() in ("N", "P", "Q", "0"):
            return user_date.upper()

        # Validate the date before asking for an hour.
        try:
            selected_date = datetime.strptime(
                user_date, "%d.%m.%Y"
            ).date()
        except ValueError:
            print(
                "Invalid date. Please enter a valid date "
                "in DD.MM.YYYY format."
            )
            continue

        if selected_date.weekday() not in WORK_DAYS:
            print(
                "Appointments can only be booked Monday to Friday."
            )
            continue

        if not any(
            slot.start.date() == selected_date for slot in slots
        ):
            print("This date is not in the displayed week.")
            continue

        if selected_date < date.today():
            print("You cannot book an appointment in the past.")
            continue

        # Ask for the hour only after validating the date.
        try:
            user_hour = prompts.ask_text(
                f"Enter appointment hour "
                f"({WORK_HOURS[0]}-{WORK_HOURS[1] - 1}, "
                "Q or 0 to go back): "
            ).strip()
        except prompts.Back:
            return "Q"

        if user_hour.upper() in ("Q", "0"):
            return "Q"

        try:
            hour = int(user_hour)
        except ValueError:
            print("Invalid hour. Please enter a whole number.")
            continue

        if hour not in range(*WORK_HOURS):
            print(
                f"Appointments must start between "
                f"{WORK_HOURS[0]}:00 and {WORK_HOURS[1] - 1}:00."
            )
            continue

        user_datetime = datetime.combine(
            selected_date, datetime.min.time()
        ).replace(hour=hour)

        if user_datetime <= datetime.now():
            print("You cannot book an appointment in the past.")
            continue

        selected_slot = None

        for slot in slots:
            if slot.start == user_datetime:
                selected_slot = slot
                break

        if selected_slot is None:
            print("This appointment is not in the displayed week.")
            continue

        if selected_slot.status != "free":
            print("This appointment is not available. Try again.")
            continue

        return selected_slot