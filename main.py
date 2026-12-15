"""TherapyLink: start-up, login, a menu for each role, and logout. Run with: python3 main.py"""

import logging
import os
import sys

import admin
import appointments
import records
import storage
import wellbeing

LOG_FILE = os.path.join(storage.DATA_DIR, "app.log")

ROLE_TITLES = {"admin": "Admin", "mhwp": "Practitioner (MHWP)", "patient": "Patient"}

SAMPLE_LOGINS = "Sample logins: admin, patient1 to patient6, mhwp1 to mhwp3 (passwords are empty: just press Enter)."

HELP_TEXT = f"""TherapyLink: a mental health management system for patients, practitioners (MHWPs) and an admin.

Usage:
  python3 main.py           start TherapyLink
  python3 main.py --reset   replace all saved data with the sample data
  python3 main.py --help    show this help

{SAMPLE_LOGINS}
Data is saved in the data folder next to main.py, and errors are logged to data/app.log."""


def setup_logging():
    """Send log messages (logins, logouts, warnings and errors) to data/app.log."""
    os.makedirs(storage.DATA_DIR, exist_ok=True)
    logging.basicConfig(level=logging.INFO,
                        filename=LOG_FILE,
                        filemode="a",
                        format="%(asctime)s - %(module)s - %(levelname)s - %(message)s")


def show_menu(title, labels, back_label):
    """Print a numbered menu and return the number chosen, asking again until it is valid; 0 is back_label."""
    print(f"\n=== {title} ===")
    for number, label in enumerate(labels, start=1):
        print(f"{number}. {label}")
    print(f"0. {back_label}")
    while True:
        choice = input("Choose an option: ").strip()
        if choice.isdigit() and int(choice) <= len(labels):
            return int(choice)
        if labels:
            print(f"Please enter a number from 0 to {len(labels)}.")
        else:
            print("Please enter 0.")


def login(users):
    """Ask for a username and password until they match a user, and return that user; return None to quit."""
    while True:
        username = input("\nUsername (0 to quit): ").strip()
        if username == "0":
            return None
        password = input("Password: ")
        user = users.get(username)
        if user is not None and user.check_password(password):
            logging.info("%s logged in", username)
            return user
        logging.info("Failed login for username %r", username)
        print("Invalid username or password.")


def menu_options(user):
    """Return this user's menu options as (label, function) pairs; each role's features are added here."""
    if user.role == "admin":
        return [
            ("Allocate a patient to an MHWP", lambda: admin.allocate_patient(storage.load_users())),
            ("Edit a user's details", lambda: admin.edit_user_details(storage.load_users())),
            ("Delete a user", lambda: admin.delete_user(storage.load_users())),
            ("Disable or enable a user", lambda: admin.change_user_status(storage.load_users())),
            ("Summary", lambda: admin.show_admin_summary(storage.load_users())),
        ]
    if user.role == "mhwp":
        return [
            ("Dashboard", lambda: records.dashboard(user, storage.load_users())),
            ("Appointments and inbox", lambda: appointments.mhwp_appointments_menu(user.username)),
            ("Patient records", lambda: records.patients_records_menu(user, storage.load_users())),
        ]
    return [
        ("Edit my details",
         lambda: wellbeing.edit_details(user, ["first_name", "last_name", "email", "emergency_email"])),
        ("Record today's mood", lambda: wellbeing.record_mood(user)),
        ("Write a journal entry", lambda: wellbeing.write_journal(user)),
        ("Read my journal", lambda: wellbeing.view_journals(user)),
        ("Search meditation and relaxation exercises", wellbeing.search_meditation),
        ("Appointments and inbox", lambda: appointments.patient_appointments_menu(user.username)),
    ]


def run_option(label, action):
    """Run one menu option; if anything unexpected goes wrong, log it and return to the menu instead of crashing."""
    try:
        action()
    except Exception as e:
        logging.exception("Unexpected error in %r: %s", label, e)
        print("Something went wrong, please try again. (The details have been logged.)")


def role_menu(username):
    """Show the logged-in user's menu until they log out, then return their latest details (None if deleted)."""
    while True:
        user = storage.load_users().get(username)  # reload so changes made by any feature are always shown
        if user is None:
            print("Your account no longer exists, so you have been logged out.")
            return None
        title = f"{ROLE_TITLES[user.role]} menu: {user.full_name()}"
        if user.disabled:
            print("\nYour account is disabled, so you can only log out. Please contact the admin.")
            show_menu(title, [], "Logout")
            return user
        options = menu_options(user)
        choice = show_menu(title, [label for label, action in options], "Logout")
        if choice == 0:
            return user
        label, action = options[choice - 1]
        run_option(label, action)


def run_app():
    """Prepare the data, then log users in and out until someone types 0 to quit."""
    print("=== Welcome to TherapyLink ===")
    storage.prepare_data()
    print(SAMPLE_LOGINS)
    while True:
        user = login(storage.load_users())
        if user is None:
            return
        user = role_menu(user.username) or user  # latest details, so a name changed this session is used
        logging.info("%s logged out", user.username)
        print(f"Goodbye, {user.first_name}. You have been logged out.")


def reset_data():
    """Replace all saved data with the sample data, after the user confirms."""
    answer = input("This replaces ALL saved data with the sample data. Type yes to continue: ")
    if answer.strip().lower() != "yes":
        print("Reset cancelled: nothing was changed.")
        return
    for name, data in storage.sample_data().items():
        storage.save(name, data)
    logging.info("All data was reset to the sample data")
    print("All data has been reset to the sample data.")


def main(arguments):
    """Start TherapyLink, or handle --help and --reset; no error ever reaches the user as a traceback."""
    if arguments in (["--help"], ["-h"]):
        print(HELP_TEXT)
        return
    if arguments not in ([], ["--reset"]):
        print(f"Unknown option: {' '.join(arguments)}\n")
        print(HELP_TEXT)
        return
    try:
        setup_logging()
        if arguments == ["--reset"]:
            reset_data()
        else:
            run_app()
    except (KeyboardInterrupt, EOFError):  # Ctrl+C, or the end of piped input
        print()
    except OSError as e:  # e.g. the data folder cannot be created or written
        print(f"TherapyLink could not use its data folder ({e}). Please check it can be written to.")
    except Exception as e:  # last resort: anything not caught by a menu option
        logging.exception("Unexpected error: %s", e)
        print("Something went wrong, so TherapyLink has to close. Please start it again: it checks and repairs "
              "its data on start-up. The details have been logged in data/app.log.")
    print("Thank you for using TherapyLink.")


if __name__ == "__main__":
    main(sys.argv[1:])
