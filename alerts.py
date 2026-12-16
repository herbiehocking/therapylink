"""Wellbeing alerts: when a patient's answers suggest a risk, tell their
MHWP (or the admin, if they have no MHWP) and, if it is urgent, their
emergency contact."""

import logging
from datetime import date, datetime, timedelta

import storage
from appointments import format_timestamp, send_email
from validation import ask_menu

# A mood at or below this score (2 Red, 1 Dark red) counts as very low
LOW_MOOD = 2
# This many very low days in a row raise an alert
LOW_MOOD_DAYS = 3


def low_mood_streak(moods, today):
    """Return True if a patient's moods are very low on each of the last
    LOW_MOOD_DAYS days, up to and including today."""
    scores = {mood["date"]: mood["score"] for mood in moods}
    for days_back in range(LOW_MOOD_DAYS):
        day = (today - timedelta(days=days_back)).isoformat()
        if day not in scores or scores[day] > LOW_MOOD:
            return False
    return True


def _next_alert_id(alerts):
    """Return an id one higher than any alert so far."""
    return max((alert["id"] for alert in alerts), default=0) + 1


def raise_alert(username, reason, urgent=False):
    """Save an alert about a patient and email whoever needs to know.

    The patient's MHWP is told, or the admin if the patient has no enabled
    MHWP. An urgent alert also emails the patient's emergency contact. The
    same reason is only raised once a day per patient: a repeat returns
    today's alert without emailing again. Return None for an unknown
    patient.
    """
    alerts = storage.load("alerts")
    today = date.today().isoformat()
    for alert in alerts:
        if (alert["patient"] == username and alert["reason"] == reason
                and alert["timestamp"].startswith(today)):
            return alert
    users = storage.load_users()
    patient = users.get(username)
    if patient is None:
        return None
    mhwp = users.get(patient.mhwp) if patient.mhwp else None
    recipient = mhwp.username if mhwp and not mhwp.disabled else "admin"
    alert = {"id": _next_alert_id(alerts), "patient": username,
             "reason": reason, "urgent": urgent, "sent_to": recipient,
             "timestamp": datetime.now().isoformat(timespec="seconds"),
             "reviewed": False}
    alerts.append(alert)
    storage.save("alerts", alerts)

    name = patient.full_name()
    send_email(recipient,
               f"{'URGENT ' if urgent else ''}Wellbeing alert: {name}",
               f"{name} ({username}): {reason}. Please review and contact "
               f"them as soon as possible.")
    if urgent and patient.emergency_email:
        send_email(patient.emergency_email,
                   f"Please check on {patient.first_name}",
                   f"You are listed as {name}'s emergency contact on "
                   f"TherapyLink. Their recent answers suggest they may need "
                   f"support, and their practitioner has been told. Please "
                   f"check on them. In an emergency, call 999.")
    logging.warning("Wellbeing alert for %s sent to %s: %s", username,
                    recipient, reason)
    return alert


def who_was_told(alert):
    """Return the sentence telling the patient who an alert went to."""
    told = ("your MHWP" if alert["sent_to"] != "admin"
            else "the TherapyLink admin")
    verb = "has"
    if alert["urgent"]:
        told += " and your emergency contact"
        verb = "have"
    return f"So that you get support, {told} {verb} been told."


def alerts_for(usernames, include_reviewed=False):
    """Return the alerts about the given patients, newest first; by default
    only those not yet reviewed."""
    alerts = [alert for alert in storage.load("alerts")
              if alert["patient"] in usernames
              and (include_reviewed or not alert["reviewed"])]
    alerts.sort(key=lambda alert: alert["timestamp"], reverse=True)
    return alerts


def mark_reviewed(alert_id):
    """Mark one alert as reviewed; return True if it was found."""
    alerts = storage.load("alerts")
    for alert in alerts:
        if alert["id"] == alert_id:
            alert["reviewed"] = True
            storage.save("alerts", alerts)
            return True
    return False


def remove_alerts_for(username):
    """Delete all alerts about a patient, for when their account is
    deleted."""
    storage.save("alerts", [alert for alert in storage.load("alerts")
                            if alert["patient"] != username])


def describe(alert):
    """Return one alert as a line of text, e.g. 'URGENT  Tue 15 Dec 2026,
    18:31  Amelia Hughes: answered PHQ-9 question 9 (...)'."""
    level = "URGENT" if alert["urgent"] else "Alert "
    return (f"{level}  {format_timestamp(alert['timestamp'])}  "
            f"{storage.name_of(alert['patient'])}: {alert['reason']}")


def review_menu(mhwp_user, users):
    """Let an MHWP mark their patients' alerts as reviewed, one at a time,
    until none are left or they go back."""
    patients = [user.username for user in users.values()
                if user.role == "patient" and user.mhwp == mhwp_user.username]
    while True:
        pending = alerts_for(patients)
        if not pending:
            print("\nThere are no wellbeing alerts to review.")
            return
        choice = ask_menu([describe(alert) for alert in pending],
                          title="Wellbeing alerts: choose one to mark as "
                                "reviewed")
        if choice == 0:
            return
        mark_reviewed(pending[choice - 1]["id"])
        print("\nAlert marked as reviewed.")
