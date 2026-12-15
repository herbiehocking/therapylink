# Architecture

How the program fits together and how it must behave. Roles are in [`plan.md`](plan.md). Everything here follows the decisions in the plan, which the group still has to agree.

## How it works

### Flow

```
START: python3 main.py [--help | --reset]
  --help -> print the help and stop; --reset -> confirm, restore the sample data and stop
  prepare_data (Herbie): first run -> create the sample data; unreadable file -> back it up and reset it;
                         users missing or unreadable -> restore the sample users
  login loop (Herbie)
    username and password -> wrong: "Invalid username or password." and ask again
    0 at the username prompt -> quit
  role menu (Herbie), reloading the user each time so every saved change shows
    deleted user -> logged out; disabled user -> told to contact the admin, only Logout works
    admin   -> allocate | edit user | delete user | disable/enable | summary      (Nathan)
    patient -> edit details | mood | journal | meditation search                 (Haytham)
               book | cancel | my appointments | inbox                           (Yuhan)
    mhwp    -> calendar | confirm or cancel requests | inbox                     (Yuhan)
               patient records | dashboard                                       (Danny)
    every menu ends with 0 Logout -> back to the login loop
  after every change -> save(<file>) (Herbie)
```

### Modules

| File | Owner | Holds |
|---|---|---|
| `main.py` | Herbie | Start-up, `--help` and `--reset`, login loop, role menus, logout, error handling and logging |
| `storage.py` | Herbie | Loading and saving every JSON file, recovering unreadable files, sample data |
| `users.py` | Herbie | `User` base class with `Admin`, `Patient` and `MHWP` subclasses |
| `admin.py` | Nathan | Admin features |
| `validation.py` | Haytham | Shared input helpers (menus, names, emails, text, moods), base exception, `MOODS` |
| `wellbeing.py` | Haytham | Patient details, mood, journal, meditation search and its catalogue |
| `appointments.py` | Yuhan | Bookings, date and time checks, `SLOT_TIMES`, calendars, emails and the inbox |
| `records.py` | Danny | `CONDITIONS`, patient records, MHWP dashboard, mood chart |

### Data

Everything lives in `data/`, next to `main.py`, which is not committed: `storage.py` creates it with the seed data on first run. Paths are built from the folder `main.py` is in, never the current working directory. Users are referred to by username everywhere. Dates are stored as `2026-12-07`, times as `14:00`, timestamps as `2026-12-07T14:05:31`.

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

**`counters.json`**: the last id used for `bookings` and `emails`, so an id is never reused.

**`app.log`**: logins, logouts, warnings and unexpected errors (with full details), never passwords.

**Unreadable files** are never deleted: `storage.py` keeps them as `<name>.json.broken-<date>-<time>`, warns the user and starts that file again.

**Sample data** (created on first run, or with `python3 main.py --reset`): `admin`, `mhwp1` to `mhwp3` and `patient1` to `patient6`, with realistic names and emails; patients 1 to 5 allocated and `patient6` unallocated for the admin to allocate; 14 days of moods per patient with different trends; a few journal entries and records; bookings confirmed this week, requested next week and one cancelled. Everything is dated from today, so it always looks current.

### Shared constants

Each is defined once, in its owner's file, and imported everywhere else. Never retype them.

| Constant | File (owner) | Holds |
|---|---|---|
| `MOODS` | `validation.py` (Haytham) | Six levels, best first: 6 Dark green (very good), 5 Light green (good), 4 Yellow (okay), 3 Orange (low), 2 Red (bad), 1 Dark red (very bad) |
| `CONDITIONS` | `records.py` (Danny) | The predefined list: e.g. Anxiety, Depression, Bipolar disorder, OCD, PTSD, Panic disorder, Eating disorder, Insomnia, ADHD, Schizophrenia |
| `SLOT_TIMES` | `appointments.py` (Yuhan) | One-hour slots starting `09:00` to `15:00` (the last ends at 16:00), Monday to Friday |

## Code interface

### Shared functions

Only functions called by someone else are listed; internal helpers are up to their owner.

| Function | Owner | In | Out / effect |
|---|---|---|---|
| `load(name)` | Herbie | File name, e.g. `"bookings"` | That file's data, or an empty dict or list if it is missing or unreadable |
| `save(name, data)` | Herbie | File name, data | Writes `data/<name>.json` safely (temporary file, then `os.replace`) |
| `load_users()`, `save_users(users)` | Herbie | | Every user as an `Admin`, `MHWP` or `Patient` object, keyed by username |
| User objects | Herbie | | `.username`, `.role`, names, `.email`, `.disabled` (patients also `.emergency_email`, `.mhwp`); `full_name()`, `check_password()`, `to_dict()`, `User.from_dict()` |
| `ask_menu(options)` | Haytham | List of option names | The chosen number; `0` means back |
| `ask_name`, `ask_email`, `ask_text` | Haytham | Prompt | A valid value, or `None` if the user typed `0` to go back |
| `ask_mood()` | Haytham | | A score from `MOODS`, or `None` |
| `ValidationError` | Haytham | | Base exception; everyone's custom exceptions extend it (Lab 5) |
| `ask_date`, `ask_time` | Yuhan | Prompt | A valid booking date or a time from `SLOT_TIMES`, or `None` |
| `ask_condition()` | Danny | | A name from `CONDITIONS`, or `None` |
| `edit_details(user, fields)` | Haytham | A user object, the fields that may be edited | Asks for each new value (Enter keeps the old one), validates, saves |
| `bookings_for(username, status=None, week_of=None)` | Yuhan | Patient or MHWP username, optional filters | Matching bookings, sorted by date and time |
| `send_email(to, subject, body)` | Yuhan | Recipient's username | Adds it to their inbox and to `data/outbox/` |
| `cancel_bookings_for(username, reason)` | Yuhan | Username | Cancels their future bookings and emails both people |
| `remove_appointments_for(username)` | Yuhan | Username | Deletes their bookings and their inbox |
| `remove_wellbeing_for(username)` | Haytham | Patient username | Deletes their moods and journal |
| `remove_record_for(username)` | Danny | Patient username | Deletes their record |
| `mood_chart(username)` | Danny | Patient username | The 14-day chart as text |

Nathan's code reuses everyone else's: reallocation calls `cancel_bookings_for`; delete calls `cancel_bookings_for` and then every `remove_..._for`; editing calls `edit_details`. Each owner keeps control of their own data.

## Behaviour

### Command-line conventions

The app should feel like one program, not five.

- **Menus** are numbered from 1; `0` goes back, or logs out from the top menu.
- **`0` at any prompt** cancels and goes back; nothing is saved.
- **Invalid input** prints one line saying what is expected, then asks the same question again. Never a traceback.
- **Success** prints one confirmation line, e.g. `Mood saved for Mon 07 Dec 2026.`
- **Dates** are typed as `DD/MM/YYYY` and shown as `Mon 07 Dec 2026`; times are 24-hour `HH:MM`.
- **Unexpected errors**: `main.py` catches anything a feature misses, logs it to `data/app.log` (Week 8 logging), says `Something went wrong, please try again.` and returns to the menu. Anything outside a menu option closes the app politely with a message, never a traceback; restarting repairs the data.

### Rules

- **Login**: usernames and passwords must match exactly; every seed password is empty.
- **Disabled users** can log in and log out, nothing else. The admin cannot be disabled or deleted.
- **Disabled MHWPs** cannot take new bookings; their patients are told to contact the admin.
- **Allocation**: one MHWP per patient. Reallocating cancels the patient's future bookings with the old MHWP and emails both.
- **Deleting a patient** cancels their future bookings (emailing the MHWP), then removes them and everything linked to them: bookings, emails, moods, journal and record.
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
- `python3 main.py --reset`: asks for `yes`, then restores the sample data; anything else changes nothing.
- A disabled user logs in: only Logout works.
- Delete an MHWP with patients and bookings: patients unallocated, bookings cancelled, emails sent.
- Two patients try to book the same slot with the same MHWP: the second is refused.
- An unallocated patient tries to book: told they need an MHWP first.
- A patient whose MHWP is disabled tries to book: refused and told to contact the admin.
- Run `python3 therapylink/main.py` from another folder: same data, nothing new created there.
- The console cannot print emoji: the mood chart falls back to letters.
