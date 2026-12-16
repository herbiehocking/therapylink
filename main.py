"""TherapyLink: start-up, login, a menu for each role, and logout. Run with:
python3 main.py"""

import logging
import os
import sys

import admin
import alerts
import appointments
import records
import screening
import storage
import validation
import wellbeing
from display import banner, rule, style, terminal_width
from users import MHWP, Patient

LOG_FILE = os.path.join(storage.DATA_DIR, "app.log")

WELCOME_TITLE = "Welcome to TherapyLink!"
WELCOME_TEXT = "Mental health support for patients and practitioners"

ROLE_TITLES = {"admin": "Admin", "mhwp": "Practitioner (MHWP)",
               "patient": "Patient"}

SAMPLE_LOGINS = ("Sample logins: admin, patient1 to patient6, mhwp1 to mhwp3 "
                 "(passwords are empty: just press Enter).")

HELP_TEXT = (
    "TherapyLink: a mental health management system for patients, "
    "practitioners (MHWPs) and an admin.\n"
    "\n"
    "Usage:\n"
    "  python3 main.py           start TherapyLink\n"
    "  python3 main.py --reset   replace all saved data with the sample data\n"
    "  python3 main.py --help    show this help\n"
    "\n"
    f"{SAMPLE_LOGINS}\n"
    "Data is saved in the data folder next to main.py, and errors are logged "
    "to data/app.log."
)


def setup_logging():
    """Send log messages (logins, logouts, warnings and errors) to
    data/app.log."""
    os.makedirs(storage.DATA_DIR, exist_ok=True)
    logging.basicConfig(level=logging.INFO,
                        filename=LOG_FILE,
                        filemode="a",
                        format="%(asctime)s - %(module)s - %(levelname)s - "
                               "%(message)s")


def login(users):
    """Ask for a username and password until they match a user, and return
    that user; return None to go back."""
    while True:
        username = input("\nUsername (0 to go back): ").strip()
        if username == "0":
            return None
        password = input("Password: ")
        user = users.get(username)
        if user is not None and user.check_password(password):
            logging.info("%s logged in", username)
            return user
        logging.info("Failed login for username %r", username)
        print("Invalid username or password.")


def register(users):
    """Create a patient or MHWP account from the user's answers and save it;
    return the new user, or None if they cancel."""
    role = validation.ask_menu(["Patient", "Practitioner (MHWP)"],
                               title="Register: choose your role")
    if role == 0:
        return None
    print("\nType 0 at any question to cancel.\n")
    questions = [
        lambda: validation.ask_username(
            "Username (3 to 20 letters or numbers): ", set(users)),
        validation.ask_new_password,
        lambda: validation.ask_name("First name: "),
        lambda: validation.ask_name("Last name: "),
        lambda: validation.ask_email("Email: "),
    ]
    if role == 1:
        questions.append(
            lambda: validation.ask_email("Emergency contact email: "))
    answers = []
    for question in questions:
        answer = question()
        if answer is None:
            print("Registration cancelled.")
            return None
        answers.append(answer)
    user = Patient(*answers) if role == 1 else MHWP(*answers)
    users[user.username] = user
    storage.save_users(users)
    logging.info("%s registered as %s", user.username, user.role)
    print(style(f"\nAccount created for {user.full_name()}. You can now log "
                f"in as {user.username}.", "green"))
    return user


def menu_options(user):
    """Return this user's menu options as (label, function) pairs; each
    role's features are added here."""
    if user.role == "admin":
        return [
            ("Allocate a patient to an MHWP",
             lambda: admin.allocate_patient(user, storage.load_users())),
            ("Edit a user's details",
             lambda: admin.edit_user_details(user, storage.load_users())),
            ("Delete a user",
             lambda: admin.delete_user(user, storage.load_users())),
            ("Disable or enable a user",
             lambda: admin.change_user_status(user, storage.load_users())),
            ("Summary",
             lambda: admin.show_admin_summary(user, storage.load_users())),
        ]
    if user.role == "mhwp":
        return [
            ("Dashboard",
             lambda: records.dashboard(user, storage.load_users())),
            ("Appointments and inbox",
             lambda: appointments.mhwp_appointments_menu(user.username)),
            ("Patient records",
             lambda: records.patients_records_menu(
                 user, storage.load_users())),
            ("Review alerts",
             lambda: alerts.review_menu(user, storage.load_users())),
        ]
    return [
        ("Edit my details",
         lambda: wellbeing.edit_details(
             user, ["first_name", "last_name", "email", "emergency_email"])),
        ("Record today's mood", lambda: wellbeing.record_mood(user)),
        ("Write a journal entry", lambda: wellbeing.write_journal(user)),
        ("Read my journal", lambda: wellbeing.view_journals(user)),
        ("Search meditation and relaxation exercises",
         wellbeing.search_meditation),
        ("Appointments and inbox",
         lambda: appointments.patient_appointments_menu(user.username)),
        ("Wellbeing questionnaires (PHQ-9, GAD-7)",
         lambda: screening.screening_menu(user)),
    ]


def run_option(label, action):
    """Run one menu option; if anything unexpected goes wrong, log it and
    return to the menu instead of crashing."""
    try:
        action()
    except Exception as e:
        logging.exception("Unexpected error in %r: %s", label, e)
        print("Something went wrong, please try again. "
              "(The details have been logged.)")


def role_menu(username):
    """Show the logged-in user's menu until they log out, then return their
    latest details (None if deleted)."""
    while True:
        # reload so changes made by any feature are always shown
        user = storage.load_users().get(username)
        if user is None:
            print("Your account no longer exists, so you have been logged "
                  "out.")
            return None
        title = f"{ROLE_TITLES[user.role]} menu: {user.full_name()}"
        if user.disabled:
            print("\nYour account is disabled, so you can only log out. "
                  "Please contact the admin.")
            validation.ask_menu([], title, back_label="Logout")
            return user
        options = menu_options(user)
        choice = validation.ask_menu([label for label, action in options],
                                     title, back_label="Logout")
        if choice == 0:
            return user
        label, action = options[choice - 1]
        run_option(label, action)


def enable_colours():
    """Let Windows consoles show the mood colours, which they otherwise
    print as raw codes such as [32m."""
    if os.name == "nt":
        # starting a subshell switches the console into the mode that
        # understands colour codes
        os.system("")


def screen_width():
    """Return the width for the welcome banner and the lines that match it:
    the terminal's width, but never narrower than the welcome text."""
    return max(len(WELCOME_TITLE) + len(WELCOME_TEXT) + 5,
               terminal_width())


def run_app():
    """Prepare the data, then let people log in, log out and register until
    someone chooses Quit."""
    enable_colours()
    width = screen_width()
    print()
    print(banner(WELCOME_TITLE, WELCOME_TEXT, width))
    storage.prepare_data()
    print("  " + SAMPLE_LOGINS)  # lines up with the welcome text
    while True:
        choice = validation.ask_menu(["Log in", "Register"],
                                     title="TherapyLink", back_label="Quit",
                                     rule_width=width)
        if choice == 0:
            return
        if choice == 2:
            register(storage.load_users())
            continue
        user = login(storage.load_users())
        if user is None:
            continue
        # latest details, so a name changed this session is used
        user = role_menu(user.username) or user
        logging.info("%s logged out", user.username)
        print(f"\nGoodbye, {user.first_name}. You have been logged out.")


def reset_data():
    """Replace all saved data with the sample data, after the user confirms."""
    answer = input("This replaces ALL saved data with the sample data. "
                   "Type yes to continue: ")
    if answer.strip().lower() != "yes":
        print("Reset cancelled: nothing was changed.")
        return
    for name, data in storage.sample_data().items():
        storage.save(name, data)
    logging.info("All data was reset to the sample data")
    print("All data has been reset to the sample data.")


def main(arguments):
    """Start TherapyLink, or handle --help and --reset; no error ever reaches
    the user as a traceback."""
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
        print(f"TherapyLink could not use its data folder ({e}). "
              "Please check it can be written to.")
    except Exception as e:  # last resort: anything not caught by a menu option
        logging.exception("Unexpected error: %s", e)
        print("Something went wrong, so TherapyLink has to close. Please "
              "start it again: it checks and repairs its data on start-up. "
              "The details have been logged in data/app.log.")
    print()
    closing = rule(screen_width())
    if closing:
        print(closing)
    print("Thank you for using TherapyLink.")


if __name__ == "__main__":
    main(sys.argv[1:])
