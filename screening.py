"""PHQ-9 and GAD-7 screening questionnaires: questions, scoring and
severity bands.

The PHQ-9 (depression) and GAD-7 (anxiety) were developed by Drs Robert L.
Spitzer, Janet B.W. Williams, Kurt Kroenke and colleagues, with an
educational grant from Pfizer Inc. No permission is required to reproduce
them. They screen for symptoms; they do not give a diagnosis.
"""

from datetime import date, datetime

import storage
from alerts import raise_alert, who_was_told
from appointments import format_timestamp
from display import box, heading, style, terminal_width
from validation import ValidationError, ask_menu

# How often each problem has bothered the patient; the score is the index
ANSWERS = ("Not at all", "Several days", "More than half the days",
           "Nearly every day")

INTRO = ("Over the last 2 weeks, how often have you been bothered by the "
         "following problem?")

# Each questionnaire: its full name, its questions, and its severity bands
# as (highest total in the band, band name); all fixed, so tuples
QUESTIONNAIRES = {
    "PHQ-9": {
        "name": "PHQ-9 (depression)",
        "questions": (
            "Little interest or pleasure in doing things",
            "Feeling down, depressed, or hopeless",
            "Trouble falling or staying asleep, or sleeping too much",
            "Feeling tired or having little energy",
            "Poor appetite or overeating",
            "Feeling bad about yourself, or that you are a failure or have "
            "let yourself or your family down",
            "Trouble concentrating on things, such as reading the newspaper "
            "or watching television",
            "Moving or speaking so slowly that other people could have "
            "noticed, or the opposite: being so fidgety or restless that "
            "you have been moving around a lot more than usual",
            "Thoughts that you would be better off dead, or of hurting "
            "yourself in some way",
        ),
        "bands": ((4, "Minimal"), (9, "Mild"), (14, "Moderate"),
                  (19, "Moderately severe"), (27, "Severe")),
    },
    "GAD-7": {
        "name": "GAD-7 (anxiety)",
        "questions": (
            "Feeling nervous, anxious, or on edge",
            "Not being able to stop or control worrying",
            "Worrying too much about different things",
            "Trouble relaxing",
            "Being so restless that it is hard to sit still",
            "Becoming easily annoyed or irritable",
            "Feeling afraid, as if something awful might happen",
        ),
        "bands": ((4, "Minimal"), (9, "Mild"), (14, "Moderate"),
                  (21, "Severe")),
    },
}

# PHQ-9 question 9 asks about thoughts of self-harm
RISK_QUESTION = ("PHQ-9", 8)

CRISIS_SUPPORT = (
    "If you are thinking about harming yourself, please get support now:\n"
    "  - In an emergency, or if you are in danger, call 999.\n"
    "  - For urgent help, call NHS 111 and choose the mental health option.\n"
    "  - Samaritans are there day or night: call 116 123 (free)."
)

NOT_A_DIAGNOSIS = ("*This is a screening questionnaire, not a diagnosis. "
                   "Your MHWP will see your results.")


def total_score(answers):
    """Return the total score for a list of answers (each 0 to 3)."""
    return sum(answers)


def severity(code, total):
    """Return the severity band for a questionnaire's total score, or raise
    ValidationError if the total is not possible for it."""
    if code not in QUESTIONNAIRES:
        raise ValidationError(f"Unknown questionnaire: {code}")
    if total < 0:
        raise ValidationError(f"{code} scores cannot be negative.")
    for highest, band in QUESTIONNAIRES[code]["bands"]:
        if total <= highest:
            return band
    raise ValidationError(f"{total} is above the highest {code} score.")


def needs_crisis_support(code, answers):
    """Return True if the answers raise a risk of self-harm (any answer
    above 'Not at all' to PHQ-9 question 9)."""
    risk_code, index = RISK_QUESTION
    return code == risk_code and answers[index] > 0


def ask_questionnaire(code):
    """Ask every question of a questionnaire and return the answers as
    scores (0 to 3), or None if the patient cancels."""
    questionnaire = QUESTIONNAIRES[code]
    questions = questionnaire["questions"]
    print("\n" + box([f"{questionnaire['name']}: {INTRO}", "",
                      style(NOT_A_DIAGNOSIS, "italic", "grey")],
                     width=terminal_width()))
    answers = []
    for number, question in enumerate(questions, start=1):
        choice = ask_menu(ANSWERS, back_label="Cancel",
                          title=f"{code} question {number} of "
                                f"{len(questions)}: {question}")
        if choice == 0:
            return None
        answers.append(choice - 1)
    return answers


def highest_score(code):
    """Return the highest possible total for a questionnaire."""
    return 3 * len(QUESTIONNAIRES[code]["questions"])


def results_for(username, code=None):
    """Return a patient's saved results, oldest first, optionally for one
    questionnaire only."""
    results = [result for result in storage.load("screenings")
               if result["patient"] == username
               and (code is None or result["questionnaire"] == code)]
    results.sort(key=lambda result: result["timestamp"])
    return results


def save_result(username, code, answers):
    """Save a result timestamped now, replacing any result for the same
    questionnaire from earlier today; return the new result."""
    now = datetime.now()
    today = now.date().isoformat()
    results = [result for result in storage.load("screenings")
               if not (result["patient"] == username
                       and result["questionnaire"] == code
                       and result["timestamp"].startswith(today))]
    result = {"patient": username, "questionnaire": code,
              "timestamp": now.isoformat(timespec="seconds"),
              "answers": answers}
    results.append(result)
    storage.save("screenings", results)
    return result


def remove_screenings_for(username):
    """Delete all of a patient's results, for when their account is
    deleted."""
    storage.save("screenings", [result for result in storage.load("screenings")
                                if result["patient"] != username])


def describe(result):
    """Return one result as a line of text, e.g. 'Tue 15 Dec 2026, 18:31
    PHQ-9 12/27 Moderate'."""
    code = result["questionnaire"]
    total = total_score(result["answers"])
    return (f"{format_timestamp(result['timestamp'])}  {code}  "
            f"{total:>2}/{highest_score(code)}  {severity(code, total)}")


def latest_summary(username, code):
    """Return a patient's latest result for a questionnaire as, e.g.,
    '13 (Moderate)', or 'none'."""
    results = results_for(username, code)
    if not results:
        return "none"
    total = total_score(results[-1]["answers"])
    return f"{total} ({severity(code, total)})"


def history_line(username, code):
    """Return a patient's results for one questionnaire on one line, oldest
    first, with the change since the first; or None if there are none."""
    results = results_for(username, code)
    if not results:
        return None
    totals = [total_score(result["answers"]) for result in results]
    steps = [f"{total} ({severity(code, total)}) on "
             f"{datetime.fromisoformat(result['timestamp']):%d %b}"
             for total, result in zip(totals, results)]
    line = f"{code}: " + " -> ".join(steps)
    change = totals[-1] - totals[0]
    if len(totals) > 1:
        if change == 0:
            line += ", no change"
        else:
            line += f", {'up' if change > 0 else 'down'} {abs(change)}"
    return line


def take_questionnaire(user, code):
    """Let a patient complete a questionnaire, save it and show the score,
    with crisis contacts if their answers raise a risk of self-harm."""
    today = date.today().isoformat()
    if any(result["timestamp"].startswith(today)
           for result in results_for(user.username, code)):
        choice = ask_menu(["Replace today's result", "Keep today's result"],
                          title=f"You have already completed the {code} "
                                f"today")
        if choice != 1:
            return
    answers = ask_questionnaire(code)
    if answers is None:
        print("\nQuestionnaire cancelled: nothing was saved.")
        return
    save_result(user.username, code, answers)
    total = total_score(answers)
    print(f"\nYour {code} score is {total} out of {highest_score(code)}: "
          f"{severity(code, total)}.")
    band = severity(code, total)
    alert = None
    if needs_crisis_support(code, answers):
        print("\n" + box(CRISIS_SUPPORT.splitlines(), "red"))
        alert = raise_alert(user.username, "answered PHQ-9 question 9 "
                            "(thoughts of self-harm)", urgent=True)
    elif band == "Severe":
        alert = raise_alert(user.username, f"severe {code} score ({total} "
                            f"out of {highest_score(code)})")
    if alert:
        print(who_was_told(alert))


def view_results(user):
    """Print a patient's questionnaire results, oldest first."""
    results = results_for(user.username)
    if not results:
        print(heading("Your questionnaire results"))
        print("You have not completed any questionnaires yet.")
        return
    print(heading("Your questionnaire results, oldest first"))
    for result in results:
        print("  " + describe(result))


def screening_menu(user):
    """Show the patient's questionnaire menu until they go back."""
    codes = tuple(QUESTIONNAIRES)
    options = [QUESTIONNAIRES[code]["name"] for code in codes]
    options.append("My past results")
    while True:
        choice = ask_menu(options, title="Wellbeing questionnaires")
        if choice == 0:
            return
        if choice == len(options):
            view_results(user)
        else:
            take_questionnaire(user, codes[choice - 1])
