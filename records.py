"""Patient records for MHWPs, and the dashboard with mood charts."""

from datetime import date, datetime, timedelta
from validation import ask_menu, ask_text, MOODS
from storage import load, save, name_of
from appointments import bookings_for, format_date, format_timestamp
import alerts
from display import MOOD_STYLES, box, heading, style, subheading
import screening


# The predefined conditions an MHWP can choose from (a tuple, so the list
# cannot be changed by accident)
CONDITIONS = ('Anxiety', 'Depression', 'Bipolar disorder', 'OCD', 'PTSD',
              'Panic disorder', 'Eating disorder', 'Insomnia', 'ADHD',
              'Schizophrenia')


def ask_condition():
    """Ask the MHWP to pick a condition from the predefined list; return it,
    or None to go back."""
    choice = ask_menu(CONDITIONS, title='Choose a condition')
    if choice == 0:
        return None
    return CONDITIONS[choice - 1]


def add_condition_to_record(record, condition):
    """Add a condition unless it is there; return True if added."""
    if condition in record['conditions']:
        print(f'\n{condition} is already in record')
        return False
    record['conditions'].append(condition)
    print(style(f'\n{condition} added to record', 'green'))
    return True


def add_note_to_record(record, mhwp_username, text):
    """Add a timestamped note from the MHWP to a record."""
    note = {'mhwp': mhwp_username,
            'timestamp': datetime.now().isoformat(timespec='seconds'),
            'text': text}
    record['notes'].append(note)
    print(style('\nNote added to record', 'green'))


def view_record(record):
    """Print a record's conditions and notes."""
    print('Conditions:', ', '.join(record['conditions']) or 'none')
    if len(record['notes']) == 0:
        print('\nNotes are empty')
    else:
        print('\nNotes:')
        for note in record['notes']:
            print(f"  {format_timestamp(note['timestamp'])}  "
                  f"{name_of(note['mhwp'])}: {note['text']}")


def remove_record_for(username):
    """Delete a patient's record, when their account is deleted."""
    records = load('records')
    if records.pop(username, None) is not None:
        save('records', records)


def get_record(records, username):
    """Return a patient's record, creating an empty one if needed."""
    return records.setdefault(username, {'conditions': [], 'notes': []})


def records_menu(mhwp_username, patients, records):
    """Let the MHWP choose a patient and add to or view their record."""
    if not patients:
        print('\nYou have no patients yet.')
        return
    while True:
        choice = ask_menu([name_of(p) for p in patients],
                          title='Your patients: choose one')
        if choice == 0:
            return
        patient = patients[choice - 1]
        record = get_record(records, patient)
        while True:
            action = ask_menu(['Add condition', 'Add note', 'View record'],
                              title=f'Record: {name_of(patient)}')
            if action == 0:
                break
            elif action == 1:
                condition = ask_condition()
                if (condition is not None
                        and add_condition_to_record(record, condition)):
                    # save straight away, so nothing is lost on closing
                    save('records', records)
            elif action == 2:
                text = ask_text('\nNote (0 to go back): ')
                if text is not None:
                    add_note_to_record(record, mhwp_username, text)
                    save('records', records)
            elif action == 3:
                print(heading(f'Record: {name_of(patient)}'))
                view_record(record)


def patients_records_menu(mhwp_user, users):
    """Open the records menu for this MHWP's patients."""
    patients = [u.username for u in users.values() if u.role == 'patient' and
                u.mhwp == mhwp_user.username]
    records = load('records')
    records_menu(mhwp_user.username, patients, records)


def mood_bar(score):
    """Return a bar of # characters as long as the mood score."""
    return '#'*score


def scores_by_date(entries):
    """Return the mood scores keyed by date."""
    result = {}
    for entry in entries:
        result[entry['date']] = entry['score']
    return result


def mood_chart(entries, today):
    """Return a patient's last 14 days of moods as a text bar chart, with the
    average and lowest score underneath."""
    scores = scores_by_date(entries)
    lines = []
    recorded = []  # (score, day) for each day with an entry
    for day_ago in range(13, -1, -1):
        day = today - timedelta(days=day_ago)
        label = day.strftime('%a %d %b')
        score = scores.get(day.isoformat())
        if score is None:
            lines.append(f'  {label}  {"":6}  -  no entry')
        else:
            recorded.append((score, day))
            # pad the bar before colouring it, so the columns line up
            bar = style(f'{mood_bar(score):6}', MOOD_STYLES[score])
            lines.append(f'  {label}  {bar}  {score}  {MOODS[score]}')
    if recorded:
        average = sum(score for score, day in recorded) / len(recorded)
        lowest, lowest_day = min(recorded, key=lambda pair: pair[0])
        lines.append('')
        lines.append(f'  Average {average:.1f} ({MOODS[round(average)]}), '
                     f'lowest {lowest} on {lowest_day.strftime("%a %d %b")}')
    else:
        lines.append('  No moods recorded in the last 14 days.')
    return '\n'.join(lines)


def latest_mood(patient_moods):
    """Return the most recent entry from one patient's moods, or None if they
    have none."""
    if not patient_moods:
        return None
    return max(patient_moods, key=lambda mood: mood['date'])


def upcoming_appointments(username):
    """Return a patient's requested or confirmed appointments that have not
    started yet, soonest first."""
    # upcoming_only uses the shared check
    return [b for b in bookings_for(username, upcoming_only=True)
            if b['status'] in ('requested', 'confirmed')]


def dashboard(mhwp_user, users):
    """Show an MHWP a summary table of all their patients, then each
    patient's details, 14-day mood chart and questionnaire results."""
    patients = [i.username for i in users.values() if i.role == 'patient' and
                i.mhwp == mhwp_user.username]
    records = load('records')
    moods = load('moods')
    if not patients:
        print('\nYou do not have any patients yet.')
        return

    rows = [('Patient', 'Conditions', 'Latest mood', 'PHQ-9', 'GAD-7',
             'Next appointment')]
    for i in patients:
        latest = latest_mood([m for m in moods if m['patient'] == i])
        upcoming = upcoming_appointments(i)
        rows.append((
            users[i].full_name(),
            ', '.join(get_record(records, i)['conditions']) or 'none',
            (f"{MOODS[latest['score']]}, "
             f"{date.fromisoformat(latest['date']):%d %b}"
             if latest else 'none'),
            screening.latest_summary(i, 'PHQ-9'),
            screening.latest_summary(i, 'GAD-7'),
            (f"{format_date(upcoming[0]['date'])} {upcoming[0]['time']}"
             if upcoming else 'none'),
        ))
    # fit each column but the last to its contents
    widths = [max(len(row[column]) for row in rows)
              for column in range(len(rows[0]) - 1)]
    print(heading(f'Dashboard: {len(patients)} patient(s)'))
    pending = alerts.alerts_for(patients)
    if pending:
        urgent = any(alert['urgent'] for alert in pending)
        print(box([f'Wellbeing alerts not yet reviewed ({len(pending)}), '
                   f'newest first; use Review alerts to clear them:']
                  + [alerts.describe(alert) for alert in pending],
                  'red' if urgent else 'yellow'))
        print()
    for row in rows:
        print('  '.join(text.ljust(width)
                        for text, width in zip(row, widths))
              + '  ' + row[-1])

    for i in patients:
        print(subheading(f'{users[i].full_name()} ({users[i].email})'))
        print('Conditions:',
              ', '.join(get_record(records, i)['conditions']) or 'none')
        print('\nMood over the last 14 days:')
        print(mood_chart([m for m in moods if m['patient'] == i],
                         date.today()))
        history = [screening.history_line(i, code)
                   for code in screening.QUESTIONNAIRES]
        history = [line for line in history if line]
        if history:
            print('\nQuestionnaires (higher scores mean more symptoms):')
            for line in history:
                print('  ' + line)
        else:
            print('\nNo questionnaires completed.')
        upcoming = upcoming_appointments(i)
        if not upcoming:
            print('\nNo upcoming appointments.')
        else:
            print('\nUpcoming appointments:')
            for b in upcoming:
                print(f"  {format_date(b['date'])} {b['time']} "
                      f"({b['status']})")
