"""Scripted walkthrough of TherapyLink: runs main.py as a user would, for
every role, and fails on any crash.

Run from the repo folder with: python tests/smoke_test.py
The app is copied to a temporary folder first, so the repo's own data is
never touched.
"""

import glob
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = tempfile.mkdtemp(prefix="therapylink-smoke-")
APP = os.path.join(WORK, "app")
# the app is run from here, to prove it finds its own data
OTHER_FOLDER = os.path.join(WORK, "elsewhere")
FAILURE_SIGNS = ("Traceback", "Something went wrong")

failures = []


def next_weekday_after_today():
    """Return the first Monday-to-Friday date after today as DD/MM/YYYY (a
    date the app lets patients book)."""
    day = date.today() + timedelta(days=1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day.strftime("%d/%m/%Y")


def run(name, answers, expected=(), args=()):
    """Run main.py with the given typed answers and check it exits cleanly
    and prints everything expected."""
    result = subprocess.run(
        [sys.executable, os.path.join(APP, "main.py"), *args],
        input="\n".join(answers) + "\n", capture_output=True, text=True,
        encoding="utf-8", cwd=OTHER_FOLDER, timeout=60,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    output = result.stdout + result.stderr
    problems = []
    if result.returncode != 0:
        problems.append(f"exit code {result.returncode}")
    problems += [f"output contains {sign!r}"
                 for sign in FAILURE_SIGNS if sign in output]
    problems += [f"missing {text!r}"
                 for text in expected if text not in output]
    if problems:
        failures.append(name)
        print(f"FAIL  {name}: {'; '.join(problems)}\n----- output -----\n"
              f"{output}\n------------------")
    else:
        print(f"ok    {name}")


def main():
    """Copy the app, run every scenario in order (they share data, to test
    persistence), then report."""
    os.makedirs(APP)
    os.makedirs(OTHER_FOLDER)
    for path in glob.glob(os.path.join(REPO, "*.py")):
        shutil.copy(path, APP)
    booking_date = next_weekday_after_today()

    run("--help shows the usage", [], ["Usage:", "--reset"], args=["--help"])
    run("an unknown option shows the help", [], ["Unknown option", "Usage:"],
        args=["--nonsense"])
    run("first run creates the sample data, bad logins are refused",
        ["1", "nobody", "", "patient1", "wrong", "0", "0"],
        ["sample users and data have been created",
         "Invalid username or password"])

    run("patient: every feature, and bad menu input", [
        "1", "patient1", "",
        "abc", "99", "",  # bad menu choices are asked again
        "1", "", "", "", "",  # edit details, keeping every value
        "2", "5", "smoke test mood",  # record today's mood
        "3", "smoke test journal entry",  # write a journal entry
        "4",  # read the journal
        "5", "sleep", "0",  # meditation search, then back without opening it
        # appointments: book a slot from the calendar
        "6", "1", booking_date, "12:00",
        "2", "0",  # list my appointments, then back
        "0", "0", "0"],  # back, log out, quit
        ["Please enter a number", "Your details have been updated",
         "Your mood has been saved", "Your journal entry has been saved",
         "Calm and Relaxing Sleep", "calendar for the next",
         "Requested appointment"])

    run("MHWP: dashboard, confirm the request, calendar, inbox, records", [
        "1", "mhwp1", "",
        "1",  # dashboard
        "2", "2", "1", "1",  # appointments: confirm the first request
        "1",  # calendar
        "4", "1", "0",  # inbox: read the first email
        "0",  # back to the MHWP menu
        # records: condition, note, view
        "3", "1", "1", "2", "2", "smoke test note", "3", "0", "0",
        "0", "0"],
        ["Amelia Hughes", "Conditions: Anxiety", "Upcoming appointments",
         "Appointment confirmed.", "Your calendar for the next",
         "Subject: Appointment confirmed", "Depression added to record",
         "Note added to record", "smoke test note"])

    run("patient: changes survive a restart, confirmation email arrives", [
        "1", "patient1", "", "4", "6", "3", "1", "0", "0", "0", "0"],
        ["smoke test journal entry", "Subject: Appointment confirmed"])

    run("patient: questionnaires, with crisis contacts after PHQ-9 q9", [
        "1", "patient3", "",
        "7",  # wellbeing questionnaires
        "2", "2", "2", "2", "2", "2", "2", "2",  # GAD-7: "Several days"
        "1", "1", "1", "1", "1", "1", "1", "1", "1", "2",  # PHQ-9, q9 > 0
        "3",  # past results
        "0", "0", "0"],
        ["Your GAD-7 score is 7 out of 21: Mild.", "not a diagnosis",
         "Your PHQ-9 score is 1 out of 27: Minimal.", "Samaritans",
         "your MHWP and your emergency contact have been told",
         "Your questionnaire results, oldest first:"])

    run("a third very low mood in a row alerts the MHWP", [
        "1", "patient2", "", "2", "1", "rough day", "0",
        "1", "mhwp1", "", "2", "4", "0", "0",  # the alert email arrives
        "1",  # the dashboard lists the alert
        "4", "1",  # review it, then none are left
        "0", "0"],
        ["Your mood has been very low for a few days.",
         "your MHWP has been told", "Wellbeing alert: Oliver Bennett",
         "Wellbeing alerts not yet reviewed (1)",
         "Oliver Bennett: very low mood for 3 days in a row",
         "Alert marked as reviewed.",
         "There are no wellbeing alerts to review."])

    run("admin: summary, allocate, disable, edit, delete", [
        "1", "admin", "",
        "5",  # summary
        "1", "6", "1",  # allocate patient6 to mhwp1
        "4", "5",  # disable patient2
        "2", "1", "", "", "",  # edit mhwp1, keeping every value
        "3", "7", "1",  # delete patient4, confirming
        "0", "0"],
        ["Confirmed bookings per MHWP",
         "Lucas Martin is allocated to James Okafor",
         "Oliver Bennett is now disabled",
         "Your details have been updated", "Mohammed Khan was deleted"])

    run("a disabled user can only log out",
        ["1", "patient2", "", "0", "0"],
        ["Your account is disabled"])
    run("a deleted user can no longer log in", ["1", "patient4", "", "0"],
        ["Invalid username or password"])
    run("a new patient registers and logs in; the admin allocates them", [
        "2", "2", "0",  # start registering an MHWP, then cancel
        "2", "1",  # register as a patient
        "patient1", "newpatient",  # a taken username is refused
        "abc", "abcd", "abce", "abcd", "abcd",  # too short, then a mismatch
        "Sam", "Taylor", "sam@example.com", "kim@example.com",
        "1", "newpatient", "abcd", "0",  # log in as them, then log out
        "1", "admin", "", "1", "6", "1", "0",  # allocate them to mhwp1
        "0"],
        ["Registration cancelled.", "That username is already taken",
         "do not match", "Account created for Sam Taylor",
         "=== Patient menu: Sam Taylor ===",
         "Sam Taylor is allocated to James Okafor."])
    run("input ending mid-session closes cleanly", ["1", "patient1", ""],
        ["Thank you for using TherapyLink"])

    with open(os.path.join(APP, "data", "moods.json"), "w",
              encoding="utf-8") as file:
        file.write("{this is not json")
    run("a corrupt data file is backed up and reset", ["0"],
        ["the moods data could not be read"])
    run("--reset restores the sample data", ["yes"],
        ["All data has been reset"], args=["--reset"])

    with open(os.path.join(APP, "data", "app.log"), encoding="utf-8") as file:
        if " - ERROR - " in file.read():
            failures.append("app.log")
            print("FAIL  app.log contains errors")
    if os.path.exists(os.path.join(OTHER_FOLDER, "data")):
        failures.append("working folder")
        print("FAIL  a data folder was created in the working folder instead "
              "of next to main.py")

    shutil.rmtree(WORK, ignore_errors=True)
    print(f"\n{len(failures)} failure(s)" if failures
          else "\nAll scenarios passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
