import os
from datetime import date, datetime, timedelta

import storage
from display import box, heading, style
from validation import ValidationError, ask_menu

# Bookable time slots (a tuple, so the list cannot be changed by accident)
SLOT_TIMES = ("09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00")

# Three booking states
REQUESTED = "requested"
CONFIRMED = "confirmed"
CANCELLED = "cancelled"

# How many weeks ahead a booking can be made
MAX_WEEKS_AHEAD = 4

_DATE_IN = "%d/%m/%Y"  # User input format: 08/12/2026
_DATE_OUT = "%Y-%m-%d"  # Storage format: 2026-12-08
_TIMESTAMP = "%Y-%m-%dT%H:%M:%S"  # Email timestamp

# Month and day names for readable dates (tuples, as they never change)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# Calendar marks shown in colour: requested, confirmed and unavailable
MARK_STYLES = {"R": "yellow", "C": "green", "-": "light grey"}


# --------------------------------------------------------------------------- #
# Reading and writing bookings and emails (through the shared storage module)
# --------------------------------------------------------------------------- #

def load_bookings():
    return storage.load("bookings")


def save_bookings(bookings):
    storage.save("bookings", bookings)


def load_emails():
    return storage.load("emails")


def save_emails(emails):
    storage.save("emails", emails)


def _next_id(name, items):
    """Next id for ``name`` ("bookings" or "emails"); an id is never reused."""
    counters = storage.load("counters")
    biggest = max((item.get("id", 0) for item in items), default=0)
    new_id = max(counters.get(name, 0), biggest) + 1
    counters[name] = new_id
    storage.save("counters", counters)
    return new_id


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #

def _check_booking_date(d):
    today = date.today()
    tomorrow = today + timedelta(days=1)
    latest = today + timedelta(weeks=MAX_WEEKS_AHEAD)

    # Reject dates before tomorrow
    if d < tomorrow:
        raise ValidationError(
            "That date is in the past; pick tomorrow or later.")
    # Reject dates more than four weeks away
    if d > latest:
        raise ValidationError("That date is more than four weeks away.")
    # Reject weekends (weekday() is 0 to 6)
    if d.weekday() >= 5:
        raise ValidationError("Appointments are Monday to Friday only.")


# Convert user input into a date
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
    try:
        d = datetime.strptime(date_str, _DATE_OUT).date()
    except (ValueError, TypeError):
        raise ValidationError("Dates must be stored as YYYY-MM-DD.")
    _check_booking_date(d)
    return d


# Ask the user for a date
def ask_date(prompt="Date (DD/MM/YYYY, 0 to go back): "):
    while True:
        raw = input(prompt).strip()
        if raw == "0":
            return None
        try:
            return parse_booking_date(raw).isoformat()
        except ValidationError as exc:
            print(f"{exc}\n")


def parse_booking_time(text):
    """Turn a typed time such as '9:00' or '09:00' into a slot from
    SLOT_TIMES, or raise ValidationError."""
    message = "Pick a slot from " + ", ".join(SLOT_TIMES) + "."
    try:
        slot = datetime.strptime(text.strip(), "%H:%M").strftime("%H:%M")
    except ValueError:
        raise ValidationError(message)
    if slot not in SLOT_TIMES:
        raise ValidationError(message)
    return slot


# Ask the user for a time slot
def ask_time(prompt="Time (HH:MM, 0 to go back): "):
    """Keep asking until the time is one of SLOT_TIMES; or None for 0."""
    while True:
        raw = input(prompt).strip()
        if raw == "0":
            return None
        try:
            return parse_booking_time(raw)
        except ValidationError as exc:
            print(f"{exc}\n")


# Format a date for display
def format_date(date_str):
    """``YYYY-MM-DD`` -> ``Mon 07 Dec 2026``."""
    d = datetime.strptime(date_str, _DATE_OUT).date()
    return f"{DAYS[d.weekday()]} {d.day:02d} {MONTHS[d.month - 1]} {d.year}"


def format_timestamp(timestamp):
    """``YYYY-MM-DDTHH:MM:SS`` -> ``Tue 15 Dec 2026, 18:31``, in the same
    style as format_date."""
    moment = datetime.strptime(timestamp, _TIMESTAMP)
    return f"{format_date(moment.date().isoformat())}, {moment:%H:%M}"


# --------------------------------------------------------------------------- #
# Bookings
# --------------------------------------------------------------------------- #

# Find the booking with the given id
def _find_booking(bookings, booking_id):
    for b in bookings:
        if b.get("id") == booking_id:
            return b
    return None


def _is_upcoming(booking):
    """True if the appointment has not started yet; past ones can no longer
    be confirmed or cancelled."""
    start = datetime.strptime(f"{booking['date']} {booking['time']}",
                              f"{_DATE_OUT} %H:%M")
    return start > datetime.now()


# Request a booking
def request_booking(patient, mhwp, date_str, time_str):
    _parse_stored_date(date_str)  # Validate the date format
    if time_str not in SLOT_TIMES:  # Validate the time slot
        raise ValidationError(
            "Pick a slot from " + ", ".join(SLOT_TIMES) + ".")

    bookings = load_bookings()  # Load existing bookings
    for b in bookings:  # Reject if an active booking already exists
        if (b["mhwp"] == mhwp and b["date"] == date_str
                and b["time"] == time_str
                and b["status"] in (REQUESTED, CONFIRMED)):
            raise ValidationError(
                f"{storage.name_of(mhwp)} already has a {b['status']} "
                f"appointment at {format_date(date_str)} {time_str}."
            )

    booking = {
        "id": _next_id("bookings", bookings),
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


# Confirm a booking and send email
def confirm_booking(booking_id, by):
    bookings = load_bookings()
    b = _find_booking(bookings, booking_id)
    if b is None:
        raise ValidationError("No appointment with that id.")
    if by != b["mhwp"]:
        raise ValidationError("Only the MHWP can confirm this appointment.")
    if b["status"] != REQUESTED:
        raise ValidationError("Only a requested appointment can be confirmed.")
    if not _is_upcoming(b):
        raise ValidationError("That appointment has already passed.")

    b["status"] = CONFIRMED
    save_bookings(bookings)

    # Send email
    _email_both(b, "Appointment confirmed",
                lambda other, bk: (
                    f"Your appointment with {storage.name_of(other)} on "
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
    if not _is_upcoming(b):
        raise ValidationError("That appointment has already passed.")

    b["status"] = CANCELLED
    b["cancelled_by"] = by
    save_bookings(bookings)

    # Send email
    _email_both(b, "Appointment cancelled",
                lambda other, bk: (
                    f"Your appointment with {storage.name_of(other)} on "
                    f"{format_date(bk['date'])} at {bk['time']} was cancelled"
                    + (f" ({reason})." if reason else ".")
                ))
    return b


# --------------------------------------------------------------------------- #
# Email sending
# --------------------------------------------------------------------------- #

def send_email(to, subject, body):
    emails = load_emails()
    email = {
        "id": _next_id("emails", emails),
        "to": to,
        "subject": subject,
        "body": body,
        "timestamp": datetime.now().strftime(_TIMESTAMP),
        "read": False,
    }
    emails.append(email)
    save_emails(emails)

    outbox_dir = os.path.join(storage.DATA_DIR, "outbox")
    os.makedirs(outbox_dir, exist_ok=True)
    outbox = os.path.join(outbox_dir, f"{email['id']}.txt")
    with open(outbox, "w", encoding="utf-8") as fh:
        fh.write(f"To: {to}\nSubject: {subject}\n\n{body}\n")
    return email


def emails_for(username):
    emails = [e for e in load_emails() if e["to"] == username]
    emails.sort(key=lambda e: e["timestamp"], reverse=True)
    emails.sort(key=lambda e: e["read"])  # unread first
    return emails


# Send to both the patient and the MHWP
def _email_both(booking, subject, body_for):

    for recipient in (booking["patient"], booking["mhwp"]):
        other = (booking["mhwp"] if recipient == booking["patient"]
                 else booking["patient"])
        send_email(recipient, subject, body_for(other, booking))


# --------------------------------------------------------------------------- #
# Other utilities
# --------------------------------------------------------------------------- #

# Monday of the week containing the given day
def _monday_of(day):
    """Monday of the week containing ``day`` (a date)."""
    return day - timedelta(days=day.weekday())


# List all of a user's bookings
def bookings_for(username, status=None, week_of=None, upcoming_only=False):
    bookings = load_bookings()
    result = []
    for b in bookings:
        if b["patient"] != username and b["mhwp"] != username:
            continue
        if status is not None and b["status"] != status:
            continue
        if upcoming_only and not _is_upcoming(b):
            continue
        if week_of is not None:
            monday = _monday_of(week_of)
            d = datetime.strptime(b["date"], _DATE_OUT).date()
            if not (monday <= d < monday + timedelta(days=7)):
                continue
        result.append(b)
    result.sort(key=lambda b: (b["date"], b["time"]))
    return result


# Cancel all of a user's upcoming bookings
def cancel_bookings_for(username, reason=""):
    bookings = load_bookings()
    cancelled = []
    for b in bookings:
        if (b["patient"] == username or b["mhwp"] == username) \
                and _is_upcoming(b) \
                and b["status"] in (REQUESTED, CONFIRMED):
            b["status"] = CANCELLED
            b["cancelled_by"] = username
            cancelled.append(b)
    if cancelled:
        save_bookings(bookings)

    for b in cancelled:
        _email_both(b, "Appointment cancelled",
                    lambda other, bk: (
                        f"Your appointment with {storage.name_of(other)} on "
                        f"{format_date(bk['date'])} at {bk['time']} "
                        "was cancelled"
                        + (f" ({reason})." if reason else ".")
                    ))
    return cancelled


# Remove all of a user's bookings and emails
def remove_appointments_for(username):
    bookings = load_bookings()
    save_bookings([b for b in bookings
                   if b["patient"] != username and b["mhwp"] != username])

    emails = load_emails()
    save_emails([e for e in emails if e["to"] != username])


# --------------------------------------------------------------------------- #
# Print calendar
# --------------------------------------------------------------------------- #

def _weekdays(start, end):
    """Yield every Monday-to-Friday date from start to end, inclusive."""
    day = start
    while day <= end:
        if day.weekday() < 5:
            yield day
        day += timedelta(days=1)


def calendar_text(username):
    """A grid of an MHWP's slots from today to the last bookable day: . free,
    R requested, C confirmed, - unavailable."""
    today = date.today()
    first_bookable = today + timedelta(days=1)
    # (date, time) -> "R" or "C", built once instead of searching every
    # booking for every slot
    taken = {}
    for b in bookings_for(username):
        if b["status"] in (REQUESTED, CONFIRMED):
            taken[(b["date"], b["time"])] = (
                "R" if b["status"] == REQUESTED else "C")

    key = ("Key: . free   " + style("R", MARK_STYLES["R"]) + " requested   "
           + style("C", MARK_STYLES["C"]) + " confirmed   "
           + style("-", MARK_STYLES["-"]) + " unavailable")
    lines = [box([key]), "",
             "            " + "  ".join(slot[:2] for slot in SLOT_TIMES)]
    for day in _weekdays(today, today + timedelta(weeks=MAX_WEEKS_AHEAD)):
        if day.weekday() == 0 and day != today:
            lines.append("")  # a blank line between weeks
        cells = []
        for slot in SLOT_TIMES:
            mark = taken.get((day.isoformat(), slot))
            if mark is None:
                mark = "." if day >= first_bookable else "-"
            cells.append(style(mark, MARK_STYLES[mark])
                         if mark in MARK_STYLES else mark)
        lines.append(f"{DAYS[day.weekday()]} {day.day:02d} "
                     f"{MONTHS[day.month - 1]}  " + "   ".join(cells))
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Who may book & interactive menus
# --------------------------------------------------------------------------- #

def check_can_book(patient):
    """Return the patient's MHWP username, or raise ValidationError.

    Rejects (with a reason) when the user is not a patient, has no MHWP
    allocated, or whose MHWP is disabled.

    """
    users = storage.load("users")
    user = users.get(patient)
    if user is None or user.get("role") != "patient":
        raise ValidationError("Only a patient can book an appointment.")
    mhwp = user.get("mhwp")
    if not mhwp:
        raise ValidationError("You have no MHWP allocated; contact the admin.")
    mhwp_user = users.get(mhwp)
    if mhwp_user is None or mhwp_user.get("disabled"):
        raise ValidationError("Your MHWP is unavailable; contact the admin.")
    return mhwp


def mark_read(email_id):
    """Mark one email as read; raise ValidationError if there is no such id."""
    emails = load_emails()
    for e in emails:
        if e.get("id") == email_id:
            e["read"] = True
            save_emails(emails)
            return e
    raise ValidationError("No email with that id.")


def inbox_menu(username):
    """Show the inbox; ``*`` marks unread. Reading an email marks it read."""
    while True:
        emails = emails_for(username)
        if not emails:
            print("\nYour inbox is empty.")
            return
        labels = [f"{'*' if not e['read'] else ' '} {e['subject']}  "
                  f"({format_timestamp(e['timestamp'])})" for e in emails]
        choice = ask_menu(labels,
                          title="Inbox (* unread): choose an email to read")
        if choice == 0:
            return
        e = emails[choice - 1]
        mark_read(e["id"])
        print(heading(f"Subject: {e['subject']}"))
        print(f"Received: {format_timestamp(e['timestamp'])}")
        print("\n" + e["body"])


def patient_appointments_menu(username):
    """Patient menu: book, view & cancel, inbox."""
    while True:
        choice = ask_menu(["Book an appointment", "My appointments", "Inbox"],
                          title="Appointments")
        if choice == 0:
            return
        if choice == 1:
            try:
                mhwp = check_can_book(username)
            except ValidationError as exc:
                print(f"\n{exc}")
                continue
            print(heading(f"Your MHWP's calendar for the next "
                          f"{MAX_WEEKS_AHEAD} weeks"))
            print(calendar_text(mhwp))
            print()
            d = ask_date()
            if d is None:
                continue
            t = ask_time()
            if t is None:
                continue
            try:
                booking = request_booking(username, mhwp, d, t)
                print(style(f"\nRequested appointment #{booking['id']} on "
                            f"{format_date(d)} at {t}.", "green"))
            except ValidationError as exc:
                print(exc)

        elif choice == 2:
            active = [b for b in bookings_for(username, upcoming_only=True)
                      if b["status"] in (REQUESTED, CONFIRMED)]
            if not active:
                print("\nYou have no upcoming appointments.")
                continue
            labels = [f"#{b['id']} {format_date(b['date'])} {b['time']} with "
                      f"{storage.name_of(b['mhwp'])} ({b['status']})"
                      for b in active]
            pick = ask_menu(labels,
                            title="Your appointments: choose one to cancel")
            if pick == 0:
                continue
            b = active[pick - 1]
            reason = input("\nReason for cancelling (optional): ").strip()
            try:
                cancel_booking(b["id"], username, reason)
                print(style("\nAppointment cancelled.", "red"))
            except ValidationError as exc:
                print(exc)

        elif choice == 3:
            inbox_menu(username)


def mhwp_appointments_menu(username):
    """MHWP menu: calendar, requests, confirmed, inbox."""
    while True:
        choice = ask_menu(["My calendar", "Appointment requests",
                           "Confirmed appointments", "Inbox"],
                          title="Appointments")
        if choice == 0:
            return
        if choice == 1:
            print(heading(f"Your calendar for the next {MAX_WEEKS_AHEAD} "
                          f"weeks"))
            print(calendar_text(username))

        elif choice == 2:
            requests = bookings_for(username, status=REQUESTED,
                                    upcoming_only=True)
            if not requests:
                print("\nNo appointment requests.")
                continue
            labels = [f"#{b['id']} {format_date(b['date'])} {b['time']} with "
                      f"{storage.name_of(b['patient'])}" for b in requests]
            pick = ask_menu(labels, title="Appointment requests: choose one")
            if pick == 0:
                continue
            b = requests[pick - 1]
            answer = ask_menu(["Confirm", "Cancel the request"],
                              title=labels[pick - 1])
            try:
                if answer == 1:
                    confirm_booking(b["id"], username)
                    print(style("\nAppointment confirmed.", "green"))
                elif answer == 2:
                    cancel_booking(b["id"], username)
                    print(style("\nRequest cancelled.", "red"))
            except ValidationError as exc:
                print(f"\n{exc}")

        elif choice == 3:
            confirmed = bookings_for(username, status=CONFIRMED,
                                     upcoming_only=True)
            if not confirmed:
                print("\nNo confirmed appointments.")
                continue
            labels = [f"#{b['id']} {format_date(b['date'])} {b['time']} with "
                      f"{storage.name_of(b['patient'])}" for b in confirmed]
            pick = ask_menu(
                labels, title="Confirmed appointments: choose one to cancel")
            if pick == 0:
                continue
            b = confirmed[pick - 1]
            reason = input("\nReason for cancelling (optional): ").strip()
            try:
                cancel_booking(b["id"], username, reason)
                print(style("\nAppointment cancelled.", "red"))
            except ValidationError as exc:
                print(exc)

        elif choice == 4:
            inbox_menu(username)


# --------------------------------------------------------------------------- #
# Demo
# --------------------------------------------------------------------------- #

def demo():
    print("TherapyLink appointments demo (patient1 / mhwp1)\n")
    print("mhwp1's calendar before booking:")
    print(calendar_text("mhwp1"))
    print()

    d = ask_date()  # Ask the user for a date
    if d is None:
        print("Cancelled.")
        return
    t = ask_time()  # Ask for a time slot
    if t is None:
        print("Cancelled.")
        return

    booking = request_booking("patient1", "mhwp1", d, t)  # Book
    print(f"\nRequested appointment #{booking['id']} on {format_date(d)} "
          f"at {t}.\n")

    confirm_booking(booking["id"], "mhwp1")  # Simulate the MHWP accepting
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
