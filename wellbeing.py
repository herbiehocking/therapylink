"""Patient wellbeing: details, mood, journal and meditation search."""

import webbrowser
from storage import load, save
from datetime import date, datetime
from validation import ask_name, ask_email, ask_text, ask_menu, ask_mood
from alerts import LOW_MOOD_DAYS, low_mood_streak, raise_alert, who_was_told
from appointments import format_timestamp
from display import box, heading, style

# The built-in catalogue of exercises (a tuple, so it cannot be changed by
# accident)
MEDITATIONS = (
    {
        "title": "Mindfulness of Breath",
        "keywords": "breathing mindfulness relaxation",
        "url": "https://www.freemindfulness.org/mindfulness-of-breath"
    },
    {
        "title": "Body Scan",
        "keywords": "body, relaxation, mindfulness",
        "url": ("https://insighttimer.com/raysrhythm/guided-meditations/"
                "body-scan-for-complete-relaxation")
    },
    {
        "title": "Five Minutes to Peace",
        "keywords": "stress, anxiety, relaxation",
        "url": ("https://insighttimer.com/amyash/guided-meditations/"
                "five-minutes-to-peace")
    },
    {
        "title": "Calm and Relaxing Sleep",
        "keywords": "sleep, relaxation",
        "url": ("https://insighttimer.com/oliverjamesjenkin/"
                "guided-meditations/calm-and-relaxing-sleep")
    },
    {
        "title": "5 Minute Grounding Practice",
        "keywords": "grounding, stress, breathing",
        "url": ("https://insighttimer.com/mattalbury/guided-meditations/"
                "5-minute-grounding-practice")
    },
    {
        "title": "Progressive Muscle Relaxation",
        "keywords": "muscle tension physical relaxation stress relief",
        "url": ("https://insighttimer.com/vickyeqyoga/guided-meditations/"
                "progressive-muscle-relaxation-30")
    }
)


# How each editable field is named on screen
FIELD_LABELS = {
    "first_name": "First name",
    "last_name": "Last name",
    "email": "Email",
    "emergency_email": "Emergency contact email",
}


def edit_details(user, fields):
    """Ask for each field's new value (Enter keeps it), then save."""
    print("\nPress Enter to keep the current value for this field.")
    print("Press 0 to cancel.\n")
    changes = {}
    for field in fields:
        current_value = getattr(user, field)
        if field == "first_name" or field == "last_name":
            new_value = ask_name(f"{FIELD_LABELS[field]} [{current_value}]: ",
                                 allow_empty=True)
        else:
            new_value = ask_email(
                f"{FIELD_LABELS[field]} [{current_value}]: ", allow_empty=True)
        if new_value is None:
            print("Your changes have been cancelled.")
            return
        if new_value != "":
            changes[field] = new_value
    for field, value in changes.items():
        setattr(user, field, value)
    users = load("users")
    users[user.username] = user.to_dict()
    save("users", users)
    print(style("\nYour details have been updated successfully.", "green"))


def remove_wellbeing_for(username):
    """Delete a patient's moods and journal, when they are deleted."""
    moods = load("moods")
    journals = load("journals")
    kept_moods = []
    kept_journals = []
    for mood in moods:
        if mood["patient"] != username:
            kept_moods.append(mood)
    for journal in journals:
        if journal["patient"] != username:
            kept_journals.append(journal)
    save("moods", kept_moods)
    save("journals", kept_journals)


def record_mood(user):
    """Record today's mood with an optional comment."""
    moods = load("moods")
    today = date.today().isoformat()
    score = ask_mood()
    if score is None:
        return
    else:
        comment = input("\nWrite an optional comment to describe your mood, "
                        "or press Enter if you wish not to, or press 0 to "
                        "cancel.\nComment: ").strip()
        if comment == "0":
            return
        new_mood = {
            "patient": user.username,
            "date": today,
            "score": score,
            "comment": comment}
        for mood in moods:
            if mood["patient"] == user.username and mood["date"] == today:
                print("You have already recorded a mood for today. Please "
                      "select whether you would like to replace it.")
                choice = ask_menu(
                    ["Replace existing mood", "Keep existing mood"],
                    title="Today's mood is already recorded")
                if choice != 1:
                    return
                else:
                    moods.remove(mood)
                    break
        moods.append(new_mood)
        save("moods", moods)
        print(style("\nYour mood has been saved.", "green"))
        mine = [mood for mood in moods if mood["patient"] == user.username]
        if low_mood_streak(mine, date.today()):
            alert = raise_alert(user.username, f"very low mood for "
                                f"{LOW_MOOD_DAYS} days in a row")
            if alert:
                print("\n" + box(["Your mood has been very low for a few "
                                  "days.", who_was_told(alert),
                                  "If you need help now, call NHS 111 or "
                                  "Samaritans on 116 123."], "red"))


def write_journal(user):
    """Save a timestamped journal entry."""
    journals = load("journals")
    journal_entry = ask_text("\nPlease enter your journal entry: ")
    if journal_entry is None:
        return

    timestamp = datetime.now().isoformat(timespec="seconds")
    new_journal = {
        "patient": user.username,
        "timestamp": timestamp,
        "text": journal_entry}
    journals.append(new_journal)
    save("journals", journals)
    print(style("\nYour journal entry has been saved.", "green"))


def view_journals(user):
    """Print the patient's journal entries, newest first."""
    entries = [f"{format_timestamp(journal['timestamp'])}\n{journal['text']}"
               for journal in load("journals")[::-1]
               if journal["patient"] == user.username]
    print(heading("My journal"))
    print("\n\n".join(entries) if entries else "You have no journal entries.")


def search_meditation():
    """Search the meditations by keyword and open the chosen one."""
    keyword = ask_text("\nPlease enter a keyword to search for meditation "
                       "exercises: ")
    if keyword is None:
        return
    keyword = keyword.lower()
    results = []
    for meditation in MEDITATIONS:
        if (keyword in meditation["keywords"].lower()
                or keyword in meditation["title"].lower()):
            results.append(meditation)
    if len(results) == 0:
        print("No matching meditation exercises found.")
        return
    titles = []
    for meditation in results:
        titles.append(meditation["title"])
    choice = ask_menu(titles, title="Matching exercises: choose one to open")
    if choice == 0:
        return
    url = results[choice - 1]["url"]
    print("\n" + url)
    webbrowser.open(url)
