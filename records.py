from datetime import date, datetime, timedelta
from validation import ask_menu, ask_text, MOODS
from storage import load, save
from appointments import bookings_for, format_date


CONDITIONS = ['Anxiety', 'Depression', 'Bipolar disorder', 'OCD', 'PTSD',
              'Panic disorder', 'Eating disorder', 'Insomnia', 'ADHD', 'Schizophrenia']

def ask_condition():
    while True:
        for i in range(len(CONDITIONS)):
            print(f'{i + 1}. {CONDITIONS[i]}')
        print('0. Back')
        choice = input('Choose condition: ').strip()
        if choice == '0':
            return None
        elif choice.isdigit() and 1 <= int(choice) <= len(CONDITIONS):
            return CONDITIONS[int(choice) - 1]
        else:
            print(f'Please choose a number between 0 and {len(CONDITIONS)}')

def add_condition_to_record(record, condition):
    if condition in record['conditions']:
        print(f'{condition} is already in record')
        return False
    record['conditions'].append(condition)
    print(f'{condition} added to record')
    return True

def add_note_to_record(record, mhwp_username, text):
    note = {'mhwp': mhwp_username, 'timestamp': datetime.now().isoformat(timespec='seconds'), 'text': text}
    record['notes'].append(note)
    print('Note added to record')

def view_record(record):
    print('Conditions:', ', '.join(record['conditions']) or 'none')
    if len(record['notes']) == 0:
        print('Notes are empty')
    else:
        for note in record['notes']:
            print(note['mhwp'], note['timestamp'], note['text'])

def remove_record_for(username):
    records = load('records')
    if records.pop(username,None) is not None:
        save('records', records)

def get_record(records, username):
    return records.setdefault(username, {'conditions': [], 'notes': []})

def records_menu(mhwp_username, patients, records):
    if not patients:
        print('You have no patients yet.')
        return
    while True:
        choice = ask_menu(patients)
        if choice == 0:
            return
        patient = patients[choice - 1]
        record = get_record(records, patient)
        while True:
            action = ask_menu(['Add condition', 'Add note', 'View record'])
            if action == 0:
                break
            elif action == 1:
                condition = ask_condition()
                if condition is not None and add_condition_to_record(record, condition):
                    save('records', records)  # save straight away, so nothing is lost on closing
            elif action == 2:
                text = ask_text('Note (0 to go back): ')
                if text is not None:
                    add_note_to_record(record, mhwp_username, text)
                    save('records', records)
            elif action == 3:
                view_record(record)

def patients_records_menu(mhwp_user, users):
    patients = [u.username for u in users.values() if u.role == 'patient' and
                u.mhwp == mhwp_user.username]
    records = load('records')
    records_menu(mhwp_user.username, patients, records)

def mood_bar(score):
    return '#'*score

def scores_by_date(entries):
    result = {}
    for entry in entries:
        result[entry['date']] = entry['score']
    return result

def mood_chart(entries, today):
    scores = scores_by_date(entries)
    for day_ago in range(13,-1,-1):
        day = today - timedelta(days=day_ago)
        score = scores.get(day.isoformat())
        if score is None:
            print(f'{day.strftime('%a %d %b')} has no entry')
        else:
            print(f'{day.strftime('%a %d %b')} has score: {mood_bar(score)} {score}')

def dashboard(mhwp_user, users):
    patients = [i.username for i in users.values() if i.role == 'patient' and
                i.mhwp == mhwp_user.username]
    records = load('records')
    moods = load('moods')
    if not patients:
        print('You do not have any patients yet.')
        return
    for i in patients:
        print(users[i].first_name, users[i].last_name, users[i].email)
        record = get_record(records, i)
        print('Conditions:', ', '.join(record['conditions']) or 'none')
        patient_moods = []
        for j in moods:
            if j['patient'] == i:
                patient_moods.append(j)
        mood_chart(patient_moods, date.today())
        if patient_moods == []:
            print('No moods have been recorded')
        else:
            latest_mood = patient_moods[0]
            for j in patient_moods:
                if j['date'] > latest_mood['date']:
                    latest_mood = j
            print(MOODS[latest_mood['score']])
        upcoming_appointments = []
        for j in bookings_for(i, upcoming_only=True):  # the shared check, so appointments already started are left out
            if j['status'] == 'requested' or j['status'] == 'confirmed':
                upcoming_appointments.append(j)
        if upcoming_appointments == []:
            print('No upcoming appointments have been recorded')
        else:
            print('Upcoming appointments:')
            for j in upcoming_appointments:
                print(format_date(j['date']), j['time'], j['status'])
