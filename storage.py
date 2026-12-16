"""Loading and saving TherapyLink's data as JSON files, and the sample data
created on first run."""

import json
import logging
import os
from datetime import date, datetime, timedelta

from users import Admin, MHWP, Patient, User

# The data folder sits next to this file, so the app finds it from any
# working directory
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# Every data file and the type it holds: a dict keyed by username or name,
# or a list of records
FILE_TYPES = {
    "users": dict,
    "records": dict,
    "counters": dict,
    "moods": list,
    "journals": list,
    "bookings": list,
    "emails": list,
    "screenings": list,
    "alerts": list,
}


def data_path(name):
    """Return the full path of a data file, e.g. data/users.json."""
    if name not in FILE_TYPES:
        raise ValueError(f"Unknown data file: {name!r}")
    return os.path.join(DATA_DIR, name + ".json")


def load(name):
    """Return the contents of a data file, or an empty dict or list if it is
    missing or unreadable."""
    path = data_path(name)
    empty = FILE_TYPES[name]()
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return empty
    except (OSError, ValueError) as e:  # ValueError covers invalid JSON
        _set_aside(name, e)
        return empty
    if not isinstance(data, FILE_TYPES[name]):
        _set_aside(name, f"expected a {FILE_TYPES[name].__name__}, "
                         f"found a {type(data).__name__}")
        return empty
    return data


def save(name, data):
    """Write data to its file safely: a temporary file first, then swapped in,
    so a crash never leaves half a file."""
    path = data_path(name)
    os.makedirs(DATA_DIR, exist_ok=True)
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    os.replace(temp_path, path)


def _set_aside(name, reason):
    """Keep an unreadable data file as a dated backup, and warn the user,
    instead of crashing or deleting it."""
    path = data_path(name)
    backup = f"{path}.broken-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    number = 1
    # never overwrite an earlier backup from the same second
    while os.path.exists(backup):
        number += 1
        backup = (f"{path}.broken-"
                  f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{number}")
    try:
        os.replace(path, backup)
        kept = f"It was kept as {os.path.basename(backup)}"
    except OSError:
        kept = "It could not be backed up"
    logging.warning("Data file %s could not be read (%s). %s.",
                    name, reason, kept)
    print(f"Warning: the {name} data could not be read, so it has been "
          f"reset. {kept} in the data folder.")


def load_users():
    """Return every user as an Admin, MHWP or Patient object, keyed by
    username."""
    users = {}
    for username, data in load("users").items():
        users[username] = User.from_dict(data)
    return users


def save_users(users):
    """Save a dictionary of user objects, keyed by username."""
    save("users",
         {username: user.to_dict() for username, user in users.items()})


def name_of(username):
    """Return a user's full name for display, e.g. 'James Okafor', or the
    username if they no longer exist."""
    data = load("users").get(username)
    if data is None:
        return username
    return f"{data['first_name']} {data['last_name']}"


def prepare_data():
    """Make sure the data folder holds usable data at start-up, creating the
    sample data on first run."""
    if not os.path.exists(data_path("users")):
        for name, data in sample_data().items():
            save(name, data)
        print("First run: sample users and data have been created.")
        return
    # loading each file sets aside any unreadable one, with a warning
    for name in FILE_TYPES:
        load(name)
    try:
        users = load_users()
    except ValueError as e:
        _set_aside("users", e)
        users = {}
    if not users:
        save("users", sample_data()["users"])
        print("The user list was missing or unreadable, so the sample users "
              "have been restored.")


def _weekday_in_week(today, weeks_ahead, weekday):
    """Return a weekday (0 is Monday) in this week (0), next week (1) or last
    week (-1), as YYYY-MM-DD."""
    monday = today - timedelta(days=today.weekday())
    return (monday + timedelta(weeks=weeks_ahead, days=weekday)).isoformat()


def sample_data():
    """Return realistic sample data for every file, dated relative to today
    so it always looks current."""
    today = date.today()

    users = (
        Admin("admin", "", "Sarah", "Collins",
              "sarah.collins@therapylink.nhs.uk"),
        MHWP("mhwp1", "", "James", "Okafor",
             "james.okafor@therapylink.nhs.uk"),
        MHWP("mhwp2", "", "Priya", "Sharma",
             "priya.sharma@therapylink.nhs.uk"),
        MHWP("mhwp3", "", "Daniel", "Evans",
             "daniel.evans@therapylink.nhs.uk"),
        Patient("patient1", "", "Amelia", "Hughes",
                "amelia.hughes@example.com", "tom.hughes@example.com",
                "mhwp1"),
        Patient("patient2", "", "Oliver", "Bennett",
                "oliver.bennett@example.com", "grace.bennett@example.com",
                "mhwp1"),
        Patient("patient3", "", "Chloe", "Wright",
                "chloe.wright@example.com", "mark.wright@example.com",
                "mhwp2"),
        Patient("patient4", "", "Mohammed", "Khan",
                "mohammed.khan@example.com", "aisha.khan@example.com",
                "mhwp2"),
        Patient("patient5", "", "Ella", "O'Brien",
                "ella.obrien@example.com", "sean.obrien@example.com",
                "mhwp3"),
        # patient6 is unallocated
        Patient("patient6", "", "Lucas", "Martin",
                "lucas.martin@example.com", "julie.martin@example.com"),
    )

    # The last 14 days of mood scores (6 is best, 1 is worst), oldest first;
    # None means no entry that day
    mood_history = {
        # improving
        "patient1": (3, 3, 2, 3, 4, 4, 3, 4, 5, 4, 5, 5, 6, 5),
        # declining
        "patient2": (5, 5, 4, 4, 4, 3, 3, 3, 2, 3, 2, 2, 1, 2),
        # steady
        "patient3": (4, 4, 5, 4, 4, 4, 5, 4, 4, 5, 4, 4, 4, 5),
        # irregular
        "patient4": (4, None, 3, None, 4, 4, None, 3, 3, None, 4, None, 4, 3),
        # recovering
        "patient5": (2, 3, 3, 4, 3, 4, 4, 5, 4, 5, 5, 5, 6, 6),
    }
    comments = {
        ("patient1", 12): "Great week at work and slept well.",
        ("patient2", 12): "Couldn't get out of bed today.",
        ("patient3", 6): "Felt calm after my walk.",
        ("patient5", 0): "Hard day, lots of memories coming back.",
    }
    moods = []
    for patient, scores in mood_history.items():
        for day, score in enumerate(scores):
            if score is not None:
                moods.append({
                    "patient": patient,
                    "date": (today - timedelta(days=14 - day)).isoformat(),
                    "score": score,
                    "comment": comments.get((patient, day), ""),
                })

    def days_ago(days, time):
        """Return a timestamp a number of days before today, at the given
        time."""
        return f"{(today - timedelta(days=days)).isoformat()}T{time}"

    # Past PHQ-9 and GAD-7 answers (each 0 to 3), so trends show at once
    screening_rows = (
        ("patient1", "PHQ-9", 28, (1, 1, 1, 1, 0, 1, 1, 0, 0)),
        ("patient1", "PHQ-9", 14, (1, 0, 1, 0, 0, 1, 0, 0, 0)),
        ("patient1", "GAD-7", 28, (2, 2, 2, 1, 1, 1, 2)),
        ("patient1", "GAD-7", 14, (1, 1, 1, 1, 0, 1, 1)),
        ("patient2", "PHQ-9", 28, (1, 1, 1, 1, 1, 1, 1, 0, 0)),
        ("patient2", "PHQ-9", 14, (2, 2, 2, 2, 1, 2, 1, 1, 0)),
        ("patient2", "GAD-7", 14, (1, 1, 1, 1, 0, 1, 1)),
        ("patient3", "GAD-7", 21, (1, 0, 1, 0, 0, 1, 0)),
        ("patient5", "PHQ-9", 28, (2, 2, 2, 2, 1, 2, 2, 1, 0)),
        ("patient5", "PHQ-9", 7, (1, 1, 1, 1, 1, 1, 1, 0, 0)),
        ("patient5", "GAD-7", 7, (2, 1, 1, 1, 1, 1, 1)),
    )
    screenings = [{"patient": patient, "questionnaire": code,
                   "timestamp": days_ago(days, "18:30:00"),
                   "answers": list(answers)}
                  for patient, code, days, answers in screening_rows]

    journals = [
        {"patient": "patient1", "timestamp": days_ago(9, "21:14:05"),
         "text": "Started the breathing exercises James suggested. They "
                 "helped before my presentation."},
        {"patient": "patient1", "timestamp": days_ago(2, "20:41:37"),
         "text": "Noticed I'm worrying less about small things this week."},
        {"patient": "patient2", "timestamp": days_ago(4, "23:02:11"),
         "text": "Struggling to sleep again. Everything feels like too much "
                 "at the moment."},
    ]

    records = {
        "patient1": {"conditions": ["Anxiety"], "notes": [
            {"mhwp": "mhwp1", "timestamp": days_ago(10, "10:52:00"),
             "text": "Work-related anxiety. Practising breathing exercises; "
                     "review in two weeks."}]},
        "patient2": {"conditions": ["Depression", "Insomnia"], "notes": [
            {"mhwp": "mhwp1", "timestamp": days_ago(6, "14:30:00"),
             "text": "Low mood and poor sleep. Agreed weekly check-ins."}]},
        "patient3": {"conditions": ["Panic disorder"], "notes": []},
        "patient5": {"conditions": ["PTSD"], "notes": [
            {"mhwp": "mhwp3", "timestamp": days_ago(12, "11:05:00"),
             "text": "Started trauma-focused sessions."}]},
    }

    # (id, patient, MHWP, week: 0 this, 1 next, -1 last; weekday: 0 Monday;
    # time; status; cancelled by)
    booking_rows = (
        (1, "patient3", "mhwp2", 0, 1, "11:00", "confirmed", None),
        (2, "patient1", "mhwp1", 0, 2, "10:00", "confirmed", None),
        (3, "patient2", "mhwp1", 0, 3, "14:00", "confirmed", None),
        (4, "patient2", "mhwp1", -1, 4, "10:00", "cancelled", "patient2"),
        (5, "patient1", "mhwp1", 1, 0, "09:00", "requested", None),
        (6, "patient4", "mhwp2", 1, 1, "13:00", "requested", None),
        (7, "patient5", "mhwp3", 1, 2, "15:00", "confirmed", None),
        (8, "patient2", "mhwp1", 0, 4, "15:00", "confirmed", None),
        (9, "patient1", "mhwp1", 1, 2, "10:00", "confirmed", None),
        (10, "patient2", "mhwp1", 1, 3, "14:00", "requested", None),
        (11, "patient1", "mhwp1", 2, 1, "11:00", "requested", None),
        (12, "patient2", "mhwp1", 2, 2, "09:00", "confirmed", None),
        (13, "patient1", "mhwp1", 3, 0, "13:00", "requested", None),
        (14, "patient3", "mhwp2", 1, 3, "10:00", "confirmed", None),
        (15, "patient4", "mhwp2", 2, 2, "15:00", "requested", None),
        (16, "patient5", "mhwp3", 2, 0, "11:00", "requested", None),
    )
    bookings = []
    for (booking_id, patient, mhwp, week, weekday, time, status,
         cancelled_by) in booking_rows:
        bookings.append({
            "id": booking_id, "patient": patient, "mhwp": mhwp,
            "date": _weekday_in_week(today, week, weekday), "time": time,
            "status": status, "cancelled_by": cancelled_by,
        })

    return {
        "users": {user.username: user.to_dict() for user in users},
        "records": records,
        "counters": {"bookings": len(bookings), "emails": 0},
        "moods": moods,
        "journals": journals,
        "screenings": screenings,
        "alerts": [],
        "bookings": bookings,
        "emails": [],
    }
