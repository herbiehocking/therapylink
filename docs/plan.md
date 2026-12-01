# Plan

**Deadline: Wednesday 16 December**

We build the required features first. Extra features only start once every core feature is merged and tested.

## Decisions

*Proposed, for the group to agree. Details are in [`architecture.md`](architecture.md).

| Decision | Proposal |
|---|---|
| Interface | Command line first; a front end may come later |
| Storage | JSON files, created with the seed users on first run |
| Logins | `admin`, `patient1`, `mhwp1`, ..., all with an empty password |
| Email | Simulated in-app inbox (checking with the TA) |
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
| (a) d | Disabled users can log in and out but every action is refused | Herbie, Member 2 |
| (a) a | Allocate each patient to one MHWP | Member 2 |
| (a) b | Edit MHWP and patient information | Member 2 |
| (a) c | Delete a user | Member 2 |
| (a) d | Disable a user | Member 2 |
| (a) e | Summary: patients, MHWPs, allocations, confirmed bookings per MHWP this week | Member 2 |
| (b) a | Patient edits name, email, emergency contact email | Member 3 |
| (b) b | Mood of the day on the six-colour scale, with a comment | Member 3 |
| (b) c | Journal entries saved with date and time | Member 3 |
| (b) d | Meditation and relaxation exercises by keyword search | Member 3 |
| All | Data integrity: realistic names, emails, dates, conditions; re-prompt until valid | Member 3 |
| (b) e | Patient books and cancels on the MHWP's calendar; MHWP must confirm | Member 4 |
| (b) f | Email to the patient on every confirmation and cancellation | Member 4 |
| (c) a | MHWP calendar with requested and confirmed appointments | Member 4 |
| (c) b | MHWP confirms or cancels; email to both | Member 4 |
| (c) c | MHWP adds conditions and notes to a patient's record | Member 5 |
| (c) d | Conditions chosen from a predefined list | Member 5 |
| (c) e | MHWP dashboard: summary of all their patients and a mood chart per patient | Member 5 |
| Submission | Testing, install check on a clean machine, video | Member 5, everyone |

## Roles Overview

*Percentages are rough planning estimates of total hours, not IPAC scores.

| Name | Core | Percent |
|---|---|---|
| Herbie | Login, menus, user classes, persistence, disabled-user rule, integration, zip | 22% |
| Member 2 | Admin: allocate, edit, delete, disable, summary | 19% |
| Member 3 | Patient wellbeing (profile, mood, journal, meditation search) and shared validation | 20% |
| Member 4 | Appointments: calendar, booking, confirm and cancel, emails | 20% |
| Member 5 | MHWP records and dashboard, mood chart, testing, video | 19% |

## Getting started

- **Herbie sets up the skeleton and data format first** (users, allocations, bookings, moods, journals, records), so everyone builds against the same structure.
- **Member 3 delivers the validation helpers early** (names, emails, dates and times, conditions), because Admin, Appointments and MHWP records all use them.
- **Member 4 shares a "bookings for an MHWP" helper early**, because the admin summary and the MHWP dashboard both read bookings.
- **Member 5 writes the test checklist from the brief on day 1** and checks every pull request against it.

## Timeline

| Dates | Goal |
|---|---|
| 1 to 3 Dec | Agree this plan; skeleton and data format merged |
| 4 Dec | Validation helpers merged |
| 4 to 10 Dec | Build every core feature; pull requests merged as they land |
| 11 Dec | **Core freeze**: every required feature merged |
| 11 to 13 Dec | Full test against the checklist; fix bugs; extras only if the core is clean |
| 14 Dec | Unzip and run on a clean Mac and Windows machine; record the video |
| 15 Dec | Submit `groupNN.zip`; everyone submits IPAC |
| 16 Dec | Deadline |

## Roles

### Herbie: Core app and integration (22%)

- `main.py`: start-up, login loop, logout, and a menu per role that calls everyone's features.
- User classes: a shared `User` base class with `Admin`, `Patient` and `MHWP` subclasses.
- Persistence: load everything at start-up, save after every change, create the seed users (`admin`, `patient1` to `patientN`, `mhwp1` to `mhwpN`, empty passwords) if no data exists.
- Disabled users: they can log in and out, but every other menu option is refused with a message. Enforced once in the menu so no feature has to check it.
- Review and merge pull requests; build the final zip.

---

### Member 2: Admin (19%)

- (a) a: allocate a patient to an MHWP; one MHWP per patient. Agree with Member 4 what happens to a patient's bookings when they are reallocated.
- (a) b: edit any MHWP's or patient's details, using the shared validators.
- (a) c: delete a patient or MHWP, removing everything linked to them (allocation, bookings, moods, journal, records).
- (a) d: disable and re-enable a user.
- (a) e: summary of all patients, MHWPs and allocations, plus the number of confirmed bookings per MHWP for the current week (Monday to Sunday).

---

### Member 3: Patient wellbeing and validation (20%)

- (b) a: patient edits their name, email and emergency contact email.
- (b) b: mood of the day on the six colours in Figure 1 (dark green to dark red) with a comment.
- (b) c: journal entries, each saved with the current date and time; patients can read them back.
- (b) d: keyword search over meditation and relaxation exercises from freemindfulness.org and Insight Timer, returning titles and links that open in the browser.
- Data integrity for the whole app: validators for names, emails, dates and times, and the predefined conditions list; each re-prompts until the input is valid, using custom exceptions as in Lab 5.

---

### Member 4: Appointments and email (20%)

- Booking record: patient, MHWP, date, time slot, status (requested, confirmed, cancelled). Slots in working hours only; no past dates; no double booking.
- (b) e: patient sees their MHWP's calendar as text, picks a free slot to request, and can cancel.
- (c) a: MHWP sees their calendar with requested and confirmed appointments.
- (c) b: MHWP confirms or cancels a request.
- (b) f and (c) b: an email to the patient on every confirmation or cancellation, and to both MHWP and patient when the MHWP acts.
- Helper returning an MHWP's bookings (by status and week) for the admin summary and the dashboard.

---

### Member 5: MHWP records, dashboard and testing (19%)

- (c) c and (c) d: MHWP adds conditions (from the predefined list) and notes to their own patients' records.
- (c) e: dashboard listing all their patients (details, conditions, latest mood, upcoming appointments) and a mood chart per patient, drawn as text in the terminal.
- Test checklist covering every line of the brief; test each pull request against it; run the clean-machine install check.
- Plan and edit the video (install, then every feature); everyone records their own features.
