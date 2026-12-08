import json
import os
from datetime import date, datetime, timedelta

# Bookable one-hour slot start times
SLOT_TIMES = ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00"]

# Booking statuses
REQUESTED = "requested"
CONFIRMED = "confirmed"
CANCELLED = "cancelled"

# How many weeks ahead a booking can be made
MAX_WEEKS_AHEAD = 4

_DATE_IN = "%d/%m/%Y"  # user input format,  08/12/2026
_DATE_OUT = "%Y-%m-%d"  # storage format,  2026-12-08
_TIMESTAMP = "%Y-%m-%dT%H:%M:%S"  # email timestamp format

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class ValidationError(ValueError):
    """Base for input errors.

    Placeholder until validation.py provides the shared one.

    """


# --------------------------------------------------------------------------- #
# Herbie's storage.py
# --------------------------------------------------------------------------- #

_DATA_DIR_OVERRIDE = None


def set_data_dir(path):
    """Point the data folder somewhere else (used by the tests)."""
    global _DATA_DIR_OVERRIDE
    _DATA_DIR_OVERRIDE = path


def _data_dir():
    if _DATA_DIR_OVERRIDE:
        return _DATA_DIR_OVERRIDE
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


# Make sure data/outbox/ exists
def _ensure_data_dir():
    os.makedirs(os.path.join(_data_dir(), "outbox"), exist_ok=True)


# Load a JSON file from data
def _load(name, default):
    path = os.path.join(_data_dir(), name + ".json")
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# Save a JSON file safely (temp file, then replace)
def _save(name, data):
    _ensure_data_dir()
    path = os.path.join(_data_dir(), name + ".json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


# Load and save wrappers for bookings and emails
def load_bookings():
    return _load("bookings", [])


def save_bookings(bookings):
    _save("bookings", bookings)


def load_emails():
    return _load("emails", [])


def save_emails(emails):
    _save("emails", emails)


def _next_id(items):
    return max((item.get("id", 0) for item in items), default=0) + 1


# --------------------------------------------------------------------------- #
# Date and time validation
# --------------------------------------------------------------------------- #

def _check_booking_date(d):
    today = date.today()
    tomorrow = today + timedelta(days=1)
    latest = today + timedelta(weeks=MAX_WEEKS_AHEAD)

    if d < tomorrow:
        raise ValidationError("That date is in the past; pick tomorrow or later.")  # reject dates before tomorrow
    if d > latest:
        raise ValidationError("That date is more than four weeks away.")  # reject dates more than four weeks ahead
    if d.weekday() >= 5:  # 0-6
        raise ValidationError("Appointments are Monday to Friday only.")  # reject Saturday and Sunday


# Turn the user's DD/MM/YYYY input into a date
def parse_booking_date(text):
    """Turn ``DD/MM/YYYY`` into a ``date``, or raise ValidationError."""
    try:
        d = datetime.strptime(text.strip(), _DATE_IN).date()
    except ValueError:
        raise ValidationError("Enter a real date as DD/MM/YYYY.")
    _check_booking_date(d)
    return d


def _parse_stored_date(date_str):
    """Validate an already-stored ``YYYY-MM-DD`` booking date."""
    d = datetime.strptime(date_str, _DATE_OUT).date()
    _check_booking_date(d)
    return d


# Ask the user for a booking date
def ask_date(prompt="Date (DD/MM/YYYY, 0 to go back): "):
    while True:
        raw = input(prompt).strip()
        if raw == "0":
            return None
        try:
            return parse_booking_date(raw).isoformat()
        except ValidationError as exc:
            print(exc)


# Ask the user for a time slot
def ask_time(prompt="Time (HH:MM, 0 to go back): "):
    """Keep asking until the time is one of SLOT_TIMES; or None for 0."""
    while True:
        raw = input(prompt).strip()
        if raw == "0":
            return None
        if raw in SLOT_TIMES:
            return raw
        print("Pick a slot from " + ", ".join(SLOT_TIMES) + ".")


# Format a stored date for display
def format_date(date_str):
    """``YYYY-MM-DD`` -> ``Mon 07 Dec 2026``."""
    d = datetime.strptime(date_str, _DATE_OUT).date()
    return f"{DAYS[d.weekday()]} {d.day:02d} {MONTHS[d.month - 1]} {d.year}"


# --------------------------------------------------------------------------- #
# Bookings
# --------------------------------------------------------------------------- #

# Find the booking with the given id
def _find_booking(bookings, booking_id):
    for b in bookings:
        if b.get("id") == booking_id:
            return b
    return None


# Patient requests a booking
def request_booking(patient, mhwp, date_str, time_str):
    _parse_stored_date(date_str)  # check the date is valid and in range
    if time_str not in SLOT_TIMES: # check the time is a valid slot
        raise ValidationError("Pick a slot from " + ", ".join(SLOT_TIMES) + ".")

    bookings = load_bookings()  # load existing bookings
    for b in bookings:  # refuse if the slot is already requested or confirmed
        if (b["mhwp"] == mhwp and b["date"] == date_str
                and b["time"] == time_str
                and b["status"] in (REQUESTED, CONFIRMED)):
            raise ValidationError(
                f"{mhwp} already has a {b['status']} appointment at "
                f"{format_date(date_str)} {time_str}."
            )

    booking = {
        "id": _next_id(bookings),
        "patient": patient,
        "mhwp": mhwp,
        "date": date_str,
        "time": time_str,
        "status": REQUESTED,
        "cancelled_by": None,
    }
    bookings.append(booking)
    save_bookings(bookings)
    return booking


# MHWP confirms a booking; email both people
def confirm_booking(booking_id, by):
    bookings = load_bookings()
    b = _find_booking(bookings, booking_id)
    if b is None:
        raise ValidationError("No appointment with that id.")
    if by != b["mhwp"]:
        raise ValidationError("Only the MHWP can confirm this appointment.")
    if b["status"] != REQUESTED:
        raise ValidationError("Only a requested appointment can be confirmed.")

    b["status"] = CONFIRMED
    save_bookings(bookings)

    # Email both the patient and the MHWP
    _email_both(b, "Appointment confirmed",
                lambda other, bk: (
                    f"Your appointment with {other} on "
                    f"{format_date(bk['date'])} at {bk['time']} is confirmed."
                ))
    return b


def cancel_booking(booking_id, by, reason=""):
    bookings = load_bookings()
    b = _find_booking(bookings, booking_id)
    if b is None:
        raise ValidationError("No appointment with that id.")
    if by not in (b["patient"], b["mhwp"]):
        raise ValidationError("Only the patient or the MHWP can cancel this.")
    if b["status"] not in (REQUESTED, CONFIRMED):
        raise ValidationError("That appointment is already cancelled.")

    b["status"] = CANCELLED
    b["cancelled_by"] = by
    save_bookings(bookings)

    # Email both the patient and the MHWP
    _email_both(b, "Appointment cancelled",
                lambda other, bk: (
                        f"Your appointment with {other} on "
                        f"{format_date(bk['date'])} at {bk['time']} was cancelled"
                        + (f" ({reason})." if reason else ".")
                ))
    return b


# --------------------------------------------------------------------------- #
# Email
# --------------------------------------------------------------------------- #

def send_email(to, subject, body):
    emails = load_emails()
    email = {
        "id": _next_id(emails),
        "to": to,
        "subject": subject,
        "body": body,
        "timestamp": datetime.now().strftime(_TIMESTAMP),
        "read": False,
    }
    emails.append(email)
    save_emails(emails)

    _ensure_data_dir()
    outbox = os.path.join(_data_dir(), "outbox", f"{email['id']}.txt")
    with open(outbox, "w", encoding="utf-8") as fh:
        fh.write(f"To: {to}\nSubject: {subject}\n\n{body}\n")
    return email


def emails_for(username):
    emails = [e for e in load_emails() if e["to"] == username]
    emails.sort(key=lambda e: e["timestamp"], reverse=True)
    return emails


# Send an email to both the patient and the MHWP
def _email_both(booking, subject, body_for):

    for recipient in (booking["patient"], booking["mhwp"]):
        other = booking["mhwp"] if recipient == booking["patient"] else booking["patient"]
        send_email(recipient, subject, body_for(other, booking))


# --------------------------------------------------------------------------- #
# Shared helpers used by other modules
# --------------------------------------------------------------------------- #

# Monday of the week containing day
def _monday_of(day):
    """Monday of the week containing ``day`` (a date)."""
    return day - timedelta(days=day.weekday())


# All bookings for a patient or MHWP, with optional filters
def bookings_for(username, status=None, week_of=None):
    bookings = load_bookings()
    result = []
    for b in bookings:
        if b["patient"] != username and b["mhwp"] != username:
            continue
        if status is not None and b["status"] != status:
            continue
        if week_of is not None:
            monday = _monday_of(week_of)
            d = datetime.strptime(b["date"], _DATE_OUT).date()
            if not (monday <= d < monday + timedelta(days=7)):
                continue
        result.append(b)
    result.sort(key=lambda b: (b["date"], b["time"]))
    return result


# Cancel a user's future bookings and email both people
def cancel_bookings_for(username, reason=""):
    bookings = load_bookings()
    today = date.today().isoformat()
    cancelled = []
    for b in bookings:
        if (b["patient"] == username or b["mhwp"] == username) \
                and b["date"] >= today \
                and b["status"] in (REQUESTED, CONFIRMED):
            b["status"] = CANCELLED
            b["cancelled_by"] = username
            cancelled.append(b)
    if cancelled:
        save_bookings(bookings)

    for b in cancelled:
        _email_both(b, "Appointment cancelled",
                    lambda other, bk: (
                            f"Your appointment with {other} on "
                            f"{format_date(bk['date'])} at {bk['time']} was cancelled"
                            + (f" ({reason})." if reason else ".")
                    ))
    return cancelled


# Delete all of a user's bookings and their inbox
def remove_appointments_for(username):
    bookings = load_bookings()
    save_bookings([b for b in bookings
                   if b["patient"] != username and b["mhwp"] != username])

    emails = load_emails()
    save_emails([e for e in emails if e["to"] != username])


# --------------------------------------------------------------------------- #
# Text calender
# --------------------------------------------------------------------------- #

def calendar_text(username, week_of=None):
    """A text calendar of one week's slots for ``username``, with each status."""
    week_of = week_of or date.today()
    monday = _monday_of(week_of)
    bookings = bookings_for(username)
    lines = []
    for offset in range(5):  # Monday..Friday
        day = monday + timedelta(days=offset)
        day_str = day.isoformat()
        lines.append(f"{DAYS[day.weekday()]} {day.day:02d} "
                     f"{MONTHS[day.month - 1]} {day.year}")
        for slot in SLOT_TIMES:
            state = "free"
            for b in bookings:
                if b["date"] == day_str and b["time"] == slot:
                    state = b["status"]
                    break
            lines.append(f"  {slot}  {state}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Demo
# --------------------------------------------------------------------------- #

def demo():
    print("TherapyLink appointments demo (patient1 / mhwp1)\n")
    print("mhwp1's calendar before booking:")
    print(calendar_text("mhwp1"))
    print()

    d = ask_date()  # ask for a date
    if d is None:
        print("Cancelled.")
        return
    t = ask_time()  # ask for a time slot
    if t is None:
        print("Cancelled.")
        return

    booking = request_booking("patient1", "mhwp1", d, t)  # request the booking
    print(f"\nRequested appointment #{booking['id']} on {format_date(d)} at {t}.\n")

    confirm_booking(booking["id"], "mhwp1")  # simulate the MHWP confirming
    print("mhwp1 confirmed the appointment.\n")

    print("Inboxes after confirmation:")
    for user in ("patient1", "mhwp1"):
        for e in emails_for(user):
            print(f"  {user}: [{e['subject']}] {e['body']}")
    print()

    cancel_booking(booking["id"], "patient1", "I don't need it any more")
    print("patient1 cancelled the appointment.\n")

    print("Inboxes after cancellation:")
    for user in ("patient1", "mhwp1"):
        for e in emails_for(user):
            print(f"  {user}: [{e['subject']}] {e['body']}")
    print()

    print("mhwp1's calendar after cancellation:")
    print(calendar_text("mhwp1"))


if __name__ == "__main__":
    demo()
