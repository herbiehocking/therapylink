"""PHQ-9 and GAD-7 screening questionnaires: questions, scoring and
severity bands.

The PHQ-9 (depression) and GAD-7 (anxiety) were developed by Drs Robert L.
Spitzer, Janet B.W. Williams, Kurt Kroenke and colleagues, with an
educational grant from Pfizer Inc. No permission is required to reproduce
them. They screen for symptoms; they do not give a diagnosis.
"""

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
    "  - Samaritans are there day or night: call 116 123 (free).\n"
    "Your MHWP will also see your answers."
)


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
    print(f"\n{questionnaire['name']}: {INTRO}")
    answers = []
    for number, question in enumerate(questions, start=1):
        choice = ask_menu(ANSWERS, back_label="Cancel",
                          title=f"{code} question {number} of "
                                f"{len(questions)}: {question}")
        if choice == 0:
            return None
        answers.append(choice - 1)
    return answers
