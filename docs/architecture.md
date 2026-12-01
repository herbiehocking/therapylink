# Architecture

How the program fits together and how it must behave. Roles are in [`plan.md`](plan.md). Everything here follows the decisions in the plan, which the group still has to agree.

## How it works

### Flow

```
START
  load_all (Herbie): read data/*.json; missing or corrupt -> recreate the seed data
  login loop (Herbie)
    username and password -> wrong: "Invalid username or password." and ask again
    0 at the username prompt -> quit
  role menu (Herbie)
    disabled user -> "Your account is disabled." Only Logout works.
    admin   -> allocate | edit user | delete user | disable/enable | summary      (Member 2)
    patient -> edit details | mood | journal | meditation search                 (Member 3)
               book | cancel | my appointments | inbox                           (Member 4)
    mhwp    -> calendar | confirm or cancel requests | inbox                     (Member 4)
               patient records | dashboard                                       (Member 5)
    every menu ends with 0 Logout -> back to the login loop
  after every change -> save(<file>) (Herbie)
```

### Modules

| File | Owner | Holds |
|---|---|---|
| `main.py` | Herbie | Start-up, login loop, role menus, logout |
| `storage.py` | Herbie | Loading and saving every JSON file, seed data |
| `users.py` | Herbie | `User` base class with `Admin`, `Patient` and `MHWP` subclasses |
| `admin.py` | Member 2 | Admin features |
| `validation.py` | Member 3 | Input helpers, validators, custom exceptions, `MOODS` and `CONDITIONS` |
| `wellbeing.py` | Member 3 | Patient details, mood, journal, meditation search and its catalogue |
| `appointments.py` | Member 4 | Bookings, calendars, emails and the inbox |
| `records.py` | Member 5 | Patient records, MHWP dashboard, mood chart |

### Data

Everything lives in `data/`, which is not committed: `storage.py` creates it with the seed data on first run. Users are referred to by username everywhere. Dates are stored as `2026-12-07`, times as `14:00`, timestamps as `2026-12-07T14:05:31`.

`users.json` is loaded into `Admin`, `Patient` and `MHWP` objects (each class has `to_dict()` and `from_dict()`). The other files stay as plain lists and dictionaries.

**`users.json`**: one entry per user, keyed by username.

| Field | Type | Notes |
|---|---|---|
| `username` | text | `admin`, `patient1`, `mhwp1`, ...; never changes |
| `password` | text | Empty for every seed user |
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

**Seed data**: `admin`, `mhwp1` to `mhwp3` and `patient1` to `patient6`, with realistic names and emails, most patients already allocated, and two weeks of sample moods and a few bookings, so every screen has something to show.

### Shared constants

Defined once in `validation.py` and imported everywhere. Never retype them.

| Constant | Holds |
|---|---|
| `MOODS` | Six levels, best first: 6 Dark green (very good), 5 Light green (good), 4 Yellow (okay), 3 Orange (low), 2 Red (bad), 1 Dark red (very bad) |
| `CONDITIONS` | The predefined list, agreed with Member 5: e.g. Anxiety, Depression, Bipolar disorder, OCD, PTSD, Panic disorder, Eating disorder, Insomnia, ADHD, Schizophrenia |
| `SLOT_TIMES` | `09:00` to `16:00`, one-hour slots, Monday to Friday |

## Code interface

### Shared functions

Only functions called by someone else are listed; internal helpers are up to their owner.

| Function | Owner | In | Out / effect |
|---|---|---|---|
| `load(name)` | Herbie | File name, e.g. `"bookings"` | That file's data |
| `save(name, data)` | Herbie | File name, data | Writes `data/<name>.json` safely (temporary file, then `os.replace`) |
| `ask_menu(options)` | Member 3 | List of option names | The chosen number; `0` means back |
| `ask_name`, `ask_email`, `ask_date`, `ask_time`, `ask_text` | Member 3 | Prompt | A valid value, or `None` if the user typed `0` to go back |
| `ask_mood()`, `ask_condition()` | Member 3 | | A score from `MOODS`, a name from `CONDITIONS`, or `None` |
| `bookings_for(username, status=None, week_of=None)` | Member 4 | Patient or MHWP username, optional filters | Matching bookings, sorted by date and time |
| `send_email(to, subject, body)` | Member 4 | Recipient's username | Adds it to their inbox and to `data/outbox/` |
| `cancel_bookings_for(username, reason)` | Member 4 | Username | Cancels their future bookings and emails both people |
| `remove_wellbeing_for(username)` | Member 3 | Patient username | Deletes their moods and journal |
| `remove_record_for(username)` | Member 5 | Patient username | Deletes their record |
| `mood_chart(username)` | Member 5 | Patient username | The 14-day chart as text |

Member 2's delete and reallocate call `cancel_bookings_for` and the `remove_..._for` functions, so each owner keeps control of their own data.

## Behaviour

### Command-line conventions

The app should feel like one program, not five.

- **Menus** are numbered from 1; `0` goes back, or logs out from the top menu.
- **`0` at any prompt** cancels and goes back; nothing is saved.
- **Invalid input** prints one line saying what is expected, then asks the same question again. Never a traceback.
- **Success** prints one confirmation line, e.g. `Mood saved for Mon 07 Dec 2026.`
- **Dates** are typed as `DD/MM/YYYY` and shown as `Mon 07 Dec 2026`; times are 24-hour `HH:MM`.
- **Unexpected errors**: `main.py` catches anything a feature misses, logs it to `data/app.log` (Week 8 logging), says `Something went wrong, please try again.` and returns to the menu.

### Rules

- **Login**: usernames and passwords must match exactly; every seed password is empty.
- **Disabled users** can log in and log out, nothing else. The admin cannot be disabled or deleted.
- **Allocation**: one MHWP per patient. Reallocating cancels the patient's future bookings with the old MHWP and emails both.
- **Deleting a patient** removes them and everything linked to them: bookings, moods, journal, record and emails.
- **Deleting an MHWP** cancels their future bookings (emailing each patient), leaves their patients unallocated, then removes them.
- **Booking**: only an allocated patient can book, with their own MHWP; slots from `SLOT_TIMES`, from tomorrow up to four weeks ahead; a slot that is already requested or confirmed cannot be booked again.
- **Cancelling**: the patient can cancel a requested or confirmed booking; the MHWP can confirm or cancel a request and cancel a confirmed booking.
- **Emails**: every confirmation and every cancellation emails both the patient and the MHWP.
- **Current week** means Monday to Sunday of the week containing today.
- **Mood**: one entry per day; entering it again replaces today's after asking.
- **Records**: an MHWP only sees and edits their own patients.
- **Realistic data**: names use letters, spaces, hyphens and apostrophes (2 to 30 characters); emails have one `@`, a name and a domain containing a dot; dates must exist on the calendar; conditions come only from `CONDITIONS`.
- **Persistence**: every change is saved straight away, so closing the app never loses anything.

### Edge cases

- Empty input, spaces only, letters where a number is expected, a huge number: message, same prompt again.
- `31/02/2027`, `29/02/2027`, a past date, a weekend: rejected with a reason.
- Make a change, close the app, reopen: the change is still there.
- Delete `data/`, or put rubbish in one JSON file: the app warns and recovers instead of crashing.
- A disabled user logs in: only Logout works.
- Delete an MHWP with patients and bookings: patients unallocated, bookings cancelled, emails sent.
- Two patients try to book the same slot with the same MHWP: the second is refused.
- An unallocated patient tries to book: told they need an MHWP first.
- The console cannot print emoji: the mood chart falls back to letters.
