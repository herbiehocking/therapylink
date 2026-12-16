# Architecture

How the program fits together and how it behaves. Roles are in [`plan.md`](plan.md); the tests are in [`testing.md`](testing.md).

## How it works

### Flow

```
python3 main.py [--help | --reset]
  --help   print the help and stop
  --reset  ask for "yes", restore the sample data and stop
prepare_data: first run -> create the sample data; unreadable file -> back it up and reset it;
              users missing or unreadable -> restore the sample users
welcome menu: 1 Log in | 2 Register | 0 Quit
  log in: wrong details -> "Invalid username or password." and ask again; 0 -> back
  register: patient or MHWP; username, password (twice), names, email(s); 0 -> cancel
role menu, reloading the user each time so every saved change shows
  deleted user -> logged out; disabled user -> only Logout
  admin   -> allocate | edit | delete | disable or enable | summary
  patient -> edit details | record mood | write journal | read journal | meditation search
             | appointments and inbox: book | my appointments (cancel) | inbox
             | questionnaires: PHQ-9 | GAD-7 | my past results
  mhwp    -> dashboard | patient records | review alerts
             | appointments and inbox: calendar | requests (confirm or cancel)
               | confirmed (cancel) | inbox
  0 -> Logout, back to the welcome menu
every change is saved straight away
```

### Modules

| File | Owner | Holds |
|---|---|---|
| `main.py` | Herbie | Start-up, `--help` and `--reset`, the welcome menu, login, registration, role menus, logout, error handling and logging |
| `storage.py` | Herbie | Loading and saving every JSON file, recovering unreadable files, sample data |
| `users.py` | Herbie | `User` base class with `Admin`, `Patient` and `MHWP` subclasses |
| `admin.py` | Nathan | Admin features, each checking the caller is the admin |
| `display.py` | Herbie | Colours, heading rules and boxes, with plain-text fallbacks |
| `validation.py` | Haytham | Shared input helpers (menus, names, emails, text, moods), `ValidationError`, `MOODS` |
| `wellbeing.py` | Haytham | Patient details, mood, journal, meditation search and its catalogue |
| `appointments.py` | Yuhan | Bookings, date and time checks, `SLOT_TIMES`, the calendar, emails and the inbox |
| `records.py` | Danny | `CONDITIONS`, patient records, the MHWP dashboard and mood chart |
| `alerts.py` | Herbie | Wellbeing alerts: spotting a very low mood streak, raising alerts by email, and reviewing them |
| `screening.py` | Herbie | The PHQ-9 and GAD-7 questionnaires (`QUESTIONNAIRES`), scoring, severity bands, crisis contacts, and patients' results |
| `test_admin.py`, `test_alerts.py`, `test_appointments.py`, `test_display.py`, `test_records.py`, `test_screening.py`, `test_validation.py` | Herbie, Yuhan | Unit tests (`python3 -m unittest discover`) |
| `tests/smoke_test.py` | Herbie | A walkthrough that runs `main.py` as a user would, for every role |

### Data

Everything lives in `data/`, next to `main.py`, which is not committed: `storage.py` creates it with the sample data on first run. Paths are built from the folder `main.py` is in, never the current working directory. Users are referred to by username everywhere. Dates are stored as `2026-12-07`, times as `14:00`, timestamps as `2026-12-07T14:05:31`.

`users.json` is loaded into `Admin`, `Patient` and `MHWP` objects (each class has `to_dict()` and `from_dict()`). The other files stay as plain lists and dictionaries.

**`users.json`**: one entry per user, keyed by username.

| Field | Type | Notes |
|---|---|---|
| `username` | text | `admin`, `patient1`, `mhwp1`, ...; never changes |
| `password` | text | Empty for every sample user; at least 4 characters for a registered user |
| `role` | text | `admin`, `patient` or `mhwp` |
| `first_name`, `last_name`, `email` | text | |
| `disabled` | true/false | |
| `emergency_email` | text | Patients only |
| `mhwp` | text or null | Patients only: their MHWP's username (one MHWP per patient) |

**`bookings.json`**: a list.

| Field | Type | Notes |
|---|---|---|
| `id` | number | Unique, never reused |
| `patient`, `mhwp` | text | Usernames |
| `date`, `time` | text | Start of a one-hour slot |
| `status` | text | `requested`, `confirmed` or `cancelled` |
| `cancelled_by` | text or null | Username of whoever cancelled |

**`moods.json`**: a list; one entry per patient per day.

| Field | Type | Notes |
|---|---|---|
| `patient`, `date` | text | |
| `score` | number | 1 to 6, from `MOODS` |
| `comment` | text | Optional |

**`journals.json`**: a list of `patient`, `timestamp` and `text`.

**`records.json`**: one entry per patient, keyed by username: `conditions` (a list, each from `CONDITIONS`) and `notes` (a list of `mhwp`, `timestamp` and `text`).

**`emails.json`**: a list of `id`, `to` (username), `subject`, `body`, `timestamp` and `read` (true/false). Each email is also written as a text file in `data/outbox/`.

**`screenings.json`**: a list of questionnaire results: `patient`, `questionnaire` (`PHQ-9` or `GAD-7`), `timestamp` and `answers` (one score from 0 to 3 per question). Totals and severity bands are worked out from the answers when shown.

**`alerts.json`**: a list of alerts: `id`, `patient`, `reason`, `urgent`, `sent_to` (MHWP or `admin`), `timestamp` and `reviewed`.

**`counters.json`**: the last id used for `bookings` and `emails`, so an id is never reused.

**`app.log`**: logins (and failed attempts), logouts, resets, unreadable files and unexpected errors (with full details); never passwords.

**Unreadable files** are never deleted: `storage.py` keeps them as `<name>.json.broken-<date>-<time>`, warns the user and starts that file again.

**Sample data** (created on first run, or with `python3 main.py --reset`): `admin`, `mhwp1` to `mhwp3` and `patient1` to `patient6`, with realistic names and emails; patients 1 to 5 allocated and `patient6` unallocated for the admin to allocate; 14 days of moods for patients 1 to 5, each with a different trend; a few journal entries, records and past PHQ-9 and GAD-7 results; requested and confirmed bookings this week and next, and one cancelled. Everything is dated from today, so it always looks current.

### Shared constants

Each is defined once, in its owner's file, and imported wherever it is needed. The fixed lists are tuples, so they cannot be changed by accident.

| Constant | File (owner) | Holds |
|---|---|---|
| `MOODS` | `validation.py` (Haytham) | Six levels, best first: 6 Dark green (very good), 5 Light green (good), 4 Yellow (okay), 3 Orange (low), 2 Red (bad), 1 Dark red (very bad) |
| `CONDITIONS` | `records.py` (Danny) | Anxiety, Depression, Bipolar disorder, OCD, PTSD, Panic disorder, Eating disorder, Insomnia, ADHD, Schizophrenia |
| `SLOT_TIMES` | `appointments.py` (Yuhan) | One-hour slots starting `09:00` to `15:00` (the last ends at 16:00), Monday to Friday |
| `QUESTIONNAIRES` | `screening.py` (Herbie) | The PHQ-9 (9 questions) and GAD-7 (7 questions), each answered `Not at all` (0) to `Nearly every day` (3), with their official severity bands |

## Code interface

### Shared functions

Functions used outside their own file. `main.py` also calls each feature's menu function (for example `admin.allocate_patient` or `records.dashboard`).

| Function | Owner | In | Out / effect |
|---|---|---|---|
| `load(name)`, `save(name, data)` | Herbie | File name, e.g. `"bookings"` | The file's data (an empty dict or list if it is missing or unreadable); `save` writes it safely (a temporary file, then `os.replace`) |
| `load_users()`, `save_users(users)` | Herbie | | Every user as an `Admin`, `MHWP` or `Patient` object, keyed by username |
| `name_of(username)` | Herbie | Username | The user's full name for display, or the username if they no longer exist |
| User objects | Herbie | | `.username`, `.role`, names, `.email`, `.disabled` (patients also `.emergency_email`, `.mhwp`); `full_name()`, `check_password()`, `to_dict()`, `User.from_dict()` |
| `ask_menu(options, title=None, back_label="Back")` | Haytham | Option names, an optional title | Prints a numbered menu and returns the number chosen; `0` is `back_label` |
| `ask_name`, `ask_email`, `ask_text` | Haytham | Prompt | A valid value, or `None` if the user typed `0` to go back |
| `ask_username(prompt, taken)`, `ask_new_password()` | Herbie | Prompt, usernames in use | A new, unused username (in lower case) or a password typed twice, or `None` for `0` |
| `ask_mood()` | Haytham | | A score from `MOODS`, or `None` |
| `ValidationError` | Haytham | | The one exception for bad input (a `ValueError`): the booking checks raise it, and the menus print its message |
| `edit_details(user, fields)` | Haytham | A user object, the fields that may be edited | Asks for each new value (Enter keeps the old one, `0` cancels), validates, saves |
| `format_date(date_str)`, `format_timestamp(timestamp)` | Yuhan | A stored date or timestamp | Readable text, e.g. `Mon 07 Dec 2026` or `Tue 15 Dec 2026, 18:31` |
| `bookings_for(username, status=None, week_of=None, upcoming_only=False)` | Yuhan | Patient or MHWP username, optional filters | Matching bookings, sorted by date and time |
| `send_email(to, subject, body)` | Yuhan | Recipient's username | Adds it to their inbox and to `data/outbox/` |
| `cancel_bookings_for(username, reason="")` | Yuhan | Username | Cancels their upcoming bookings and emails both people |
| `remove_appointments_for(username)` | Yuhan | Username | Deletes their bookings and their inbox |
| `remove_wellbeing_for(username)` | Haytham | Patient username | Deletes their moods and journal |
| `remove_record_for(username)` | Danny | Patient username | Deletes their record |
| `raise_alert(username, reason, urgent=False)` | Herbie | Patient username, reason | Saves the alert and emails the MHWP or admin (and the emergency contact if urgent); once per reason per day |
| `remove_alerts_for(username)` | Herbie | Patient username | Deletes their alerts |
| `remove_screenings_for(username)` | Herbie | Patient username | Deletes their questionnaire results |
| `latest_summary(username, code)`, `history_line(username, code)` | Herbie | Patient username, `PHQ-9` or `GAD-7` | The latest score and band, e.g. `13 (Moderate)`, or every result with the change since the first, for the dashboard |

Nathan's code reuses everyone else's: reallocation calls `cancel_bookings_for`; delete calls `cancel_bookings_for` and then every `remove_..._for`; editing calls `edit_details`.

## Behaviour

### Command-line conventions

- **Display**: colours and line characters only on terminals that can show them; plain text otherwise, or when `NO_COLOR` is set.
- **Menus** are numbered from 1; `0` goes back, or logs out from the top menu.
- **`0` at any prompt** cancels and goes back; nothing is saved.
- **Invalid input** prints one line saying what is expected, then asks the same question again.
- **Success** prints one confirmation line, e.g. `Your mood has been saved.`
- **Dates** are typed as `DD/MM/YYYY` and shown as `Mon 07 Dec 2026`; times are 24-hour, typed as `9:00` or `09:00`.
- **Unexpected errors**: `main.py` catches anything a feature misses, logs it to `data/app.log` (Week 8 logging), says `Something went wrong, please try again. (The details have been logged.)` and returns to the menu. Anything outside a menu option closes the app with a message instead of a traceback; restarting repairs the data.

### Rules

- **Login**: usernames and passwords must match exactly; every sample password is empty.
- **Registration**: anyone can register as a patient or MHWP (the admin is the only admin). Usernames are 3 to 20 letters or digits, start with a letter, and are unique in any case; passwords have at least 4 characters. New patients are unallocated until the admin allocates them.
- **Disabled users** can log in and log out, nothing else. The admin cannot be disabled, deleted or edited.
- **Disabled MHWPs** cannot take new bookings or new patients; their patients are told to contact the admin.
- **Allocation**: one MHWP per patient. Reallocating cancels the patient's upcoming bookings with the old MHWP and emails both.
- **Deleting a patient** cancels their upcoming bookings (emailing the MHWP), then removes them and everything linked to them: bookings, emails, moods, journal, record, questionnaire results and alerts.
- **Deleting an MHWP** cancels their upcoming bookings (emailing each patient), leaves their patients unallocated, then removes them.
- **Booking**: only an allocated patient can book, with their own MHWP; slots from `SLOT_TIMES`, from tomorrow up to four weeks ahead; a slot that is already requested or confirmed cannot be booked again.
- **Cancelling**: the patient can cancel a requested or confirmed booking; the MHWP can confirm or cancel a request and cancel a confirmed booking. Past appointments cannot be changed.
- **Emails**: every confirmation and every cancellation emails both the patient and the MHWP.
- **Current week** means Monday to Sunday of the week containing today.
- **Mood**: one entry per day; entering it again replaces today's after asking.
- **Questionnaires**: one PHQ-9 and one GAD-7 per day; retaking asks first, then replaces today's result. Any answer above `Not at all` to PHQ-9 question 9 (thoughts of self-harm) shows crisis contacts at once: 999, NHS 111 and Samaritans (116 123). Results say they are a screening, not a diagnosis.
- **Alerts**: urgent for PHQ-9 question 9 above `Not at all`; normal for a Severe PHQ-9 or GAD-7, or three days in a row with a mood of 2 or lower. They go to the patient's MHWP, or the admin if there is no enabled MHWP; urgent ones also email the emergency contact, without the answers. The patient is told who was told. One alert per reason per patient per day.
- **Records**: an MHWP only sees and edits their own patients.
- **Realistic data**: names use letters, spaces, hyphens and apostrophes (2 to 30 characters); emails have one `@`, a name and a domain containing a dot; dates must exist on the calendar; conditions come only from `CONDITIONS`.
- **Persistence**: every change is saved straight away, so closing the app never loses anything.

The edge cases, with steps and results, are in [`testing.md`](testing.md#edge-cases).
