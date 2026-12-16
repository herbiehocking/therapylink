# Plan

**Deadline: Wednesday 16 December**

*This is the plan from the start of the project. [`architecture.md`](architecture.md) describes what was built and [`testing.md`](testing.md) how it was tested.

We build the required features first. Extra features only start once every core feature is merged and tested.

## Decisions

*Proposed, for the group to agree. Details are in [`architecture.md`](architecture.md).

| Decision | Proposal |
|---|---|
| Interface | Command line first; a front end may come later |
| Storage | JSON files, created with the seed users on first run |
| Logins | `admin`, `patient1`, `mhwp1`, ..., all with an empty password |
| Email | Simulated in-app inbox (checking with the TA) |
| Meditation search | Built-in catalogue of real links from freemindfulness.org and Insight Timer, searched by keyword (checking with the TA) |
| Mood chart | Text chart in the terminal, last 14 days |
| Libraries | Standard library; NumPy and Pandas only where they help; Python 3.13 |

## Marks

| Band | What it takes |
|---|---|
| 60 to 64 | All or most required features, a few bugs |
| 65 to 69 | **All required features, no or minor bugs**  |
| 70 to 79 | As above, plus major extra features, research, commercial-quality robustness |

The assessor runs it on core Python, NumPy and Pandas only, so the app must install and run with no extra setup, and must never crash or show a traceback.

## Required features

Letters refer to the brief.

| Brief | Feature | Owner |
|---|---|---|
| All | Login and logout for all three roles | Herbie |
| All | Persistence across sessions | Herbie |
| (a) d | Disabled users can log in and out but every action is refused | Herbie, Nathan |
| (a) a | Allocate each patient to one MHWP | Nathan |
| (a) b | Edit MHWP and patient information | Nathan |
| (a) c | Delete a user | Nathan |
| (a) d | Disable a user | Nathan |
| (a) e | Summary: patients, MHWPs, allocations, confirmed bookings per MHWP this week | Nathan |
| (b) a | Patient edits name, email, emergency contact email | Haytham |
| (b) b | Mood of the day on the six-colour scale, with a comment | Haytham |
| (b) c | Journal entries saved with date and time | Haytham |
| (b) d | Meditation and relaxation exercises by keyword search | Haytham |
| All | Data integrity, re-prompting until valid: names and emails (Haytham), dates and times (Yuhan), conditions (Danny) | Haytham, Yuhan, Danny |
| (b) e | Patient books and cancels on the MHWP's calendar; MHWP must confirm | Yuhan |
| (b) f | Email to the patient on every confirmation and cancellation | Yuhan |
| (c) a | MHWP calendar with requested and confirmed appointments | Yuhan |
| (c) b | MHWP confirms or cancels; email to both | Yuhan |
| (c) c | MHWP adds conditions and notes to a patient's record | Danny |
| (c) d | Conditions chosen from a predefined list | Danny |
| (c) e | MHWP dashboard: summary of all their patients and a mood chart per patient | Danny |
| Submission | Testing, install check on a clean machine, video | Danny, everyone |

## Roles Overview

*Percentages are rough planning estimates of total hours, not IPAC scores.

| Name | Core | Percent |
|---|---|---|
| Herbie | Login, menus, user classes, persistence, disabled-user rule, integration, zip | 22% |
| Nathan | Admin: allocate, edit, delete, disable, summary | 19% |
| Haytham | Patient wellbeing (profile, mood, journal, meditation search) and shared input checks | 17% |
| Yuhan | Appointments: calendar, booking, confirm and cancel, emails, date and time checks | 22% |
| Danny | MHWP records and dashboard, conditions list, mood chart, testing, video | 20% |

## Getting started

- **Herbie sets up the core and data format** (users, allocations, bookings, moods, journals, records), so everyone builds against the same structure; each feature is then wired into the menus as its pull request is merged.
- **Haytham delivers the input helpers early** (menus, names, emails, text, moods), because every role uses them.
- **Yuhan shares a "bookings for an MHWP" helper early**, because the admin summary and the MHWP dashboard both read bookings.
- **Danny writes the test checklist from the brief on day 1** and checks every pull request against it.

## Timeline

| Dates | Goal |
|---|---|
| 1 to 3 Dec | Agree this plan; skeleton and data format merged |
| 4 Dec | Validation helpers merged |
| 4 to 10 Dec | Build every core feature; pull requests merged as they land |
| 11 Dec | **Core freeze**: every required feature merged |
| 11 to 13 Dec | Full test against the checklist; fix bugs; extras only if the core is clean |
| 14 Dec | Unzip and run on a clean Mac and Windows machine; record the video |
| 15 Dec | Submit `group02.zip`; everyone submits IPAC |
| 16 Dec | Deadline |

## Submission

- One `group02.zip` (50MB max) on Moodle, containing every `.py` file and a 5 to 7 minute `.mp4`: part 1 installs the app, part 2 demonstrates every feature (not the code).
- Each member submits their own IPAC form on Moodle. Late IPAC forms are penalised.

## Roles

### Herbie: Core app and integration (22%)

- `main.py`: start-up, `--help` and `--reset`, login loop, logout, a menu per role that calls everyone's features, and a safety net so no error ever shows a traceback.
- User classes: a shared `User` base class with `Admin`, `Patient` and `MHWP` subclasses.
- Persistence: load everything at start-up, save after every change, create the sample data (`admin`, `patient1` to `patient6`, `mhwp1` to `mhwp3`, empty passwords) if no data exists, and back up and reset any unreadable file. File paths are built from the folder `main.py` is in, so the app works whichever folder it is run from.
- Disabled users: they can log in and out, but every other menu option is refused with a message. Enforced once in the menu so no feature has to check it.
- Review and merge pull requests; build the final zip.

---

### Nathan: Admin (19%)

- (a) a: allocate a patient to an MHWP; one MHWP per patient. Agree with Yuhan what happens to a patient's bookings when they are reallocated.
- (a) b: edit any MHWP's or patient's details, using Haytham's shared `edit_details`.
- (a) c: delete a patient or MHWP, removing everything linked to them (allocation, bookings, emails, moods, journal, records) through each owner's remove function.
- (a) d: disable and re-enable a user.
- (a) e: summary of all patients, MHWPs and allocations, plus the number of confirmed bookings per MHWP for the current week (Monday to Sunday).

---

### Haytham: Patient wellbeing and input checks (17%)

- (b) a: patient edits their name, email and emergency contact email, through a shared `edit_details` that Nathan's admin edit also uses.
- (b) b: mood of the day on the six colours in Figure 1 (dark green to dark red) with a comment.
- (b) c: journal entries, each saved with the current date and time; patients can read them back.
- (b) d: keyword search over a built-in catalogue of real meditation and relaxation exercises from freemindfulness.org and Insight Timer, returning titles and links that open in the browser.
- Input checks shared by every role: menus, names, emails, free text and moods; each re-prompts until the input is valid. A base exception in `validation.py` that everyone's custom exceptions extend, as in Lab 5.

---

### Yuhan: Appointments and email (22%)

- Booking record: patient, MHWP, date, time slot, status (requested, confirmed, cancelled). Slots in working hours only; no past dates; no double booking; no new bookings with a disabled MHWP.
- Date and time checks, in `appointments.py`: real calendar dates, weekdays only, times from `SLOT_TIMES`, tomorrow up to four weeks ahead; re-prompts until valid.
- (b) e: patient sees their MHWP's calendar as text, picks a free slot to request, and can cancel.
- (c) a: MHWP sees their calendar with requested and confirmed appointments.
- (c) b: MHWP confirms or cancels a request.
- (b) f and (c) b: an email to the patient on every confirmation or cancellation, and to both MHWP and patient when the MHWP acts.
- Helper returning an MHWP's bookings (by status and week) for the admin summary and the dashboard.
- Remove functions for Nathan's delete: cancel a user's future bookings, and delete their bookings and inbox.

---

### Danny: MHWP records, dashboard and testing (20%)

- (c) c and (c) d: MHWP adds conditions and notes to their own patients' records. Owns the predefined `CONDITIONS` list and `ask_condition`, in `records.py`, so made-up conditions are never accepted.
- (c) e: dashboard listing all their patients (details, conditions, latest mood, upcoming appointments) and a mood chart per patient, drawn as text in the terminal.
- Test checklist covering every line of the brief; test each pull request against it; run the clean-machine install check.
- Plan and edit the video (install, then every feature); everyone records their own features.
