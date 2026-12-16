# Test checklist

One row for every line of the [project brief](plan.md#required-features), plus the edge cases in [architecture.md](architecture.md#edge-cases). Each row says how to test it by hand, what should happen, and which automated tests also cover it.

## How to test

1. Start each section from the sample data: `python3 main.py --reset`, type `yes`, then `python3 main.py`.
2. At the welcome menu choose `1` (Log in), then give a username and an empty password (just press Enter).
3. Run the rows of a section in order: some rely on an earlier row (noted in the steps).

**Sample data:** patient1 Amelia Hughes and patient2 Oliver Bennett are allocated to mhwp1 James Okafor; patient3 Chloe Wright and patient4 Mohammed Khan to mhwp2 Priya Sharma; patient5 Ella O'Brien to mhwp3 Daniel Evans; patient6 Lucas Martin is unallocated. The admin is Sarah Collins.

**Menus:**

- **Admin:** 1 Allocate, 2 Edit, 3 Delete, 4 Disable or enable, 5 Summary. User lists show mhwp1 to mhwp3 as options 1 to 3, then patient1 to patient6 as 4 to 9.
- **Patient:** 1 Edit my details, 2 Record today's mood, 3 Write a journal entry, 4 Read my journal, 5 Search meditation, 6 Appointments and inbox (1 Book, 2 My appointments, 3 Inbox), 7 Wellbeing questionnaires.
- **MHWP:** 1 Dashboard, 2 Appointments and inbox (1 My calendar, 2 Appointment requests, 3 Confirmed appointments, 4 Inbox), 3 Patient records, 4 Review alerts.

**Automated tests** (run on Ubuntu and Windows by GitHub on every pull request):

- `python3 -m unittest discover`: the unit tests in `test_admin.py`, `test_appointments.py` and `test_records.py`.
- `python3 tests/smoke_test.py`: a walkthrough that runs `main.py` as a user would, for every role (scenarios are quoted below in *italics*).
- `python3 -m pycodestyle .`: PEP 8.

**Result key:** Pass, Fail (with the issue or fix), or Not run.

## Results

Run on Wed 16 Dec 2026 against `main` at `19e3e60` (the branch that added this checklist changes only documentation).

- **Every row passes** (I1 in part: see the row).
- **How:** each row's exact keypresses were sent to `main.py`, with a fresh copy of the app and its sample data for each section, on macOS with Python 3.14.10: 72 runs of the app, with no traceback or `Something went wrong`, and no `ERROR` in any `data/app.log`. Rows covered only by unit tests (A15, E6) were checked by running the named tests.
- **Python 3.13** (the lab version): GitHub ran the unit tests, the walkthrough and the PEP 8 check on fresh Ubuntu and Windows machines for the same code, and all passed.
- **One expected result was corrected** while running (M1): free slots today show `-`, but today's own appointments still show `R` or `C`, so the MHWP can see them.
- **Registration** (R1 to R4) was added afterwards, at the module leader's request on the forum, and its rows were run the same way.
- **Questionnaires** (Q1 to Q8) and **wellbeing alerts** (W1 to W6) were added later as extra features, and their rows were run the same way.
- **Not yet checked:** a clean-machine install (I1) and the mood colours on a Windows console.

## Login and logout

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| L1 | Every user type logs in with a username and an empty password (Note 1) | Log in as `admin`, then `mhwp1`, then `patient1`, each with an empty password | The role's menu, titled with the name, e.g. `=== Patient menu: Amelia Hughes ===` | *every role scenario* | Pass |
| L2 | Wrong details are refused | Log in as `nobody`; then `patient1` with password `wrong` | `Invalid username or password.` each time, then asked again | *first run creates the sample data, bad logins are refused* | Pass |
| L3 | Every user type logs out | From each role's menu, choose `0` | `Goodbye, <first name>. You have been logged out.` and back at the login | *every role scenario* | Pass |
| L4 | Quit | At the welcome menu, choose `0` (Quit) | `Thank you for using TherapyLink.` and the app closes | *every scenario* | Pass |

## Registration

The module leader confirmed on the forum that users must be able to create an account, as well as the pre-registered sample users.

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| R1 | A new patient registers and logs in | Welcome menu: 2, 1 (Patient); username `sam1`, password `abcd` twice, `Sam`, `Taylor`, `sam@example.com`, `kim@example.com`. Log in as `sam1`; 6, 1. As the admin: 5 | `Account created for Sam Taylor. You can now log in as sam1.`; the patient menu; `You have no MHWP allocated; contact the admin.`; the Summary shows `Sam Taylor (sam1) -> Unallocated` | *a new patient registers and logs in; the admin allocates them* | Pass |
| R2 | A new MHWP registers and logs in | Welcome menu: 2, 2 (MHWP); username `drlee`, password `secret` twice, `Maya`, `Lee`, `maya.lee@example.com`. Log in as `drlee`; 1 | `Account created for Maya Lee.`; the MHWP menu; `You do not have any patients yet.` | none | Pass |
| R3 | Bad usernames, passwords, names and emails are refused | Register as a patient; try usernames `patient1`, `9lives`, `ab`, `Sam_1`; passwords `abc`, then `abcd` and `abce`; first name `A`; email `sam@` | `That username is already taken. Please choose another.`, `...must start with a letter and use only letters and numbers...`, `...must be between 3 and 20 characters...`, `Your password must be at least 4 characters...`, `The passwords do not match...`, then the D1 and D2 messages | `test_validation.py`, *a new patient registers ...* | Pass |
| R4 | Registering can be cancelled | At the role menu choose `0`; then register again and type `0` at any question | Back at the welcome menu; `Registration cancelled.`; nothing is saved | *a new patient registers ...* | Pass |

## Admin

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| A1 | (a)a Allocate a patient to an MHWP | Admin: 1, choose 6 (Lucas Martin), then 1 (James Okafor) | `Lucas Martin is allocated to James Okafor.`; Summary lists `Lucas Martin (patient6) -> James Okafor (mhwp1)` | *admin: summary, allocate, ...* | Pass |
| A2 | One MHWP per patient: reallocating cancels upcoming bookings with the old MHWP | Admin: 1, choose 1 (Amelia Hughes), then 2 (Priya Sharma). Log in as patient1: 6, 3 | Amelia is allocated to Priya; her upcoming bookings with James are cancelled and both get an `Appointment cancelled` email giving the reason | `test_cancel_bookings_for` | Pass |
| A3 | Allocating to the current MHWP changes nothing | Admin: 1, choose 2 (Oliver Bennett), then 1 (James Okafor) | `Oliver Bennett is already allocated to James Okafor.` | `test_allocating_to_the_same_mhwp_says_already` | Pass |
| A4 | A patient cannot be allocated to a disabled MHWP | Admin: 4, 3 (disable Daniel Evans); then 1, choose any patient | Only James Okafor and Priya Sharma are offered. Re-enable Daniel afterwards (4, 3) | `test_disabled_mhwp_is_not_offered`, `test_no_enabled_mhwps` | Pass |
| A5 | (a)b Edit an MHWP's information | Admin: 2, 1 (James Okafor); type `Jim`, press Enter for the rest | `Your details have been updated successfully.`; the MHWP menu title shows `Jim Okafor` | *admin: summary, allocate, ...* (keeps every value) | Pass |
| A6 | (a)b Edit a patient's information, including the emergency email | Admin: 2, 8 (Ella O'Brien); keep the names, set email `ella@example.org` and emergency email `sean@example.org` | `Your details have been updated successfully.`; as patient5, Edit my details shows the new emails as the current values | none | Pass |
| A7 | (a)b Bad values are refused while editing | Admin: 2, 4 (Amelia Hughes); first name `A1`, then `x`; email `amelia@` | The name and email messages from D1 and D2, then the same question again | none | Pass |
| A8 | Deleting asks first | Admin: 3, 5 (Oliver Bennett), then 0 | Nothing is deleted; Oliver can still log in | none | Pass |
| A9 | (a)d Disable a user: they can log in and out, nothing else | Admin: 4, 5 (Oliver Bennett). Log in as `patient2` | `Oliver Bennett is now disabled.`; patient2 sees `Your account is disabled, so you can only log out. Please contact the admin.` and only `0. Logout` | *admin: summary, allocate, ...*, *a disabled user can only log out* | Pass |
| A10 | (a)d Enable the user again | Admin: 4, 5 (Enable Oliver Bennett). Log in as `patient2` | `Oliver Bennett is now enabled.`; the full patient menu is back | none | Pass |
| A11 | The admin cannot be disabled, deleted or edited | Admin: open 2, 3 and 4 | Sarah Collins is never in the list | none | Pass |
| A12 | (a)c Delete a patient: their bookings are cancelled and their data removed | Admin: 3, 7 (Mohammed Khan), 1 to confirm. Then log in as `patient4`; and as mhwp2 open the inbox | `Mohammed Khan was deleted.`; patient4 gets `Invalid username or password.`; Priya has an `Appointment cancelled` email for his request | *admin: summary, allocate, ...*, *a deleted user can no longer log in*, `test_remove_appointments_for`, `test_remove_record_for` | Pass |
| A13 | (a)c Delete an MHWP: their patients become unallocated | Admin: 3, 3 (Daniel Evans), 1. Then 5 (Summary) | `Daniel Evans was deleted.`; Ella O'Brien shows as `Unallocated`; her booking with Daniel is cancelled | none | Pass |
| A14 | (a)e Summary: patients, MHWPs, allocations, confirmed bookings per MHWP this week | Straight after a reset: Admin: 5 | `Patients: 6`, `MHWPs: 3`, each patient's allocation, and `Confirmed bookings per MHWP (Mon .. to Sun ..)` with this week's dates and a count for each MHWP | `test_admin_can_see_the_summary`, *admin: summary, ...* | Pass |
| A15 | Only the admin can run admin features | Covered by unit test (not reachable from the menus) | `Permission Denied: Admin Access Required` and no change | `test_non_admins_are_refused_and_nothing_changes`, `test_only_admin_passes_the_check` | Pass |

## Patient

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| P1 | (b)a Edit own name, email and emergency email | patient1: 1; type `Amelia-Rose`, Enter, `amelia@example.org`, Enter | `Your details have been updated successfully.`; the menu title shows `Amelia-Rose Hughes` | *patient: every feature, ...* (keeps every value) | Pass |
| P2 | (b)a Enter keeps a value, 0 cancels every change | patient1: 1; Enter, then `0` | `Your changes have been cancelled.`; nothing changed | none | Pass |
| P3 | (b)b Mood of the day as a colour code, with a comment | patient3: 2; the six moods show in colour from `6. Dark green (Very good)` to `1. Dark red (Very bad)`; choose 5, comment `Good walk` | `Your mood has been saved.`; mhwp2's dashboard shows today's mood | *patient: every feature, ...* | Pass |
| P4 | (b)b One mood per day: a second asks before replacing | patient3: 2 again, choose 4, comment, then 2 (Keep) and again 1 (Replace) | `You have already recorded a mood for today...`; Keep leaves 5, Replace saves 4 | none | Pass |
| P5 | (b)c Journal entry saved with the date and time | patient1: 3, `Felt calmer today`; then 4 | `Your journal entry has been saved.`; the journal shows it first, under today's date and time, e.g. `Wed 16 Dec 2026, 14:05` | *patient: every feature, ...*, *patient: changes survive a restart, ...* | Pass |
| P6 | (b)c An empty journal entry is refused | patient1: 3, press Enter | `The text field cannot be empty. Please try again.` | none | Pass |
| P7 | (b)d Meditation search by keyword | patient1: 5, `sleep` | A menu of matching exercises including `Calm and Relaxing Sleep`; choosing one prints its link and opens it in the browser | *patient: every feature, ...* | Pass |
| P8 | (b)d A search with no match | patient1: 5, `zzz` | `No matching meditation exercises found.` | none | Pass |
| P9 | (b)e Book from the MHWP's calendar | patient1: 6, 1; the 4-week grid shows `.` free, `R`, `C` and `-`; type the first weekday after today and `12:00` | `Requested appointment #<id> on <date> at 12:00.`; the slot shows `R` on mhwp1's calendar | *patient: every feature, ...*, `test_calendar_marks_requested_and_confirmed` | Pass |
| P10 | (b)e A booked slot cannot be booked again | patient2: 6, 1; the same date and time as P9 | `James Okafor already has a requested appointment at <date> 12:00.` | `test_double_booking_rejected` | Pass |
| P11 | (b)e Bad dates and times are refused | patient1: 6, 1; try `31/02/2027`, yesterday, a Saturday, a date five weeks ahead, then `16:00` and `9:30` | `Enter a real date as DD/MM/YYYY.`, `That date is in the past; pick tomorrow or later.`, `Appointments are Monday to Friday only.`, `That date is more than four weeks away.`, `Pick a slot from 09:00, 10:00, ..., 15:00.` | date and time tests in `test_appointments.py` | Pass |
| P12 | (b)e Cancel an appointment | patient1: 6, 2, choose the P9 booking, reason `Feeling better` | `Appointment cancelled.`; the slot is free again on the calendar | `test_patient_cancel`, `test_calendar_cancelled_slot_is_free` | Pass |
| P13 | (b)f An email for every confirmation and cancellation | After P12: patient1: 6, 3 (confirmation emails are checked in M2) | An unread `* Appointment cancelled` email; opening it shows the subject, the date received and the body with the reason; a copy is in `data/outbox/` | `test_confirm_sends_two_emails`, `test_patient_cancel`, `test_send_email_writes_outbox`, *patient: changes survive a restart, ...* | Pass |
| P14 | Booking needs an allocated, enabled MHWP | patient6: 6, 1. Then as the admin: 4, 2 (disable Priya Sharma), and as patient3: 6, 1 | `You have no MHWP allocated; contact the admin.`; `Your MHWP is unavailable; contact the admin.` | `test_check_can_book_unallocated`, `test_check_can_book_disabled_mhwp` | Pass |

## MHWP

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| M1 | (c)a Calendar with requested and confirmed appointments | mhwp1: 2, 1 | A grid from today for four weeks, weekdays only, slots 09 to 15: `R` requested, `C` confirmed, `.` free; free slots today and earlier show `-` as they cannot be booked, while today's appointments still show `R` or `C` | `test_calendar_marks_requested_and_confirmed`, `test_calendar_today_unavailable_and_no_weekends` | Pass |
| M2 | (c)b Confirm a request, emailing both | mhwp1: 2, 2, choose a request, 1 (Confirm) | `Appointment confirmed.`; the patient and the MHWP each get an `Appointment confirmed` email | *MHWP: dashboard, confirm the request, ...*, `test_confirm_sends_two_emails` | Pass |
| M3 | (c)b Cancel a request or a confirmed appointment, emailing both | mhwp1: 2, 2, choose a request, 2; then 2, 3, choose one, reason `Unwell` | `Request cancelled.`; `Appointment cancelled.`; both people emailed each time | `test_patient_cancel`, `test_third_party_cannot_cancel` | Pass |
| M4 | (c)c Add a note to a patient's record | mhwp1: 3, choose Amelia Hughes, 2, `Discussed sleep routine`; then 3 (View record) | `Note added to record`; the record shows the note with the date, time and `James Okafor` | *MHWP: dashboard, ..., records* | Pass |
| M5 | (c)c, (c)d Add a condition from the predefined list | mhwp1: 3, Amelia Hughes, 1, choose Depression; then 1, Depression again | `Depression added to record`; then `Depression is already in record` | *MHWP: dashboard, ..., records* | Pass |
| M6 | An MHWP only sees their own patients | mhwp1: 3 and 1 | Only Amelia Hughes and Oliver Bennett | `test_dashboard_only_shows_the_mhwps_own_patients` | Pass |
| M7 | (c)e Dashboard: summary of all patients and a mood chart per patient | mhwp1: 1 | A table (patient, conditions, latest mood, PHQ-9, GAD-7, next appointment), then for each patient their conditions, a 14-day mood bar chart with the average and lowest, their questionnaire history, and upcoming appointments | `test_dashboard_summary_shows_each_patient`, mood chart tests, *MHWP: dashboard, ...* | Pass |
| M8 | An MHWP with no patients | Admin: 1, 5 (Ella O'Brien), 1 (James Okafor), so mhwp3 has no patients. Log in as mhwp3: 1, then 3 | `You do not have any patients yet.` on the dashboard and `You have no patients yet.` in records | `test_dashboard_says_none_for_missing_data` | Pass |

## Questionnaires (extra feature)

The PHQ-9 (depression) and GAD-7 (anxiety) are the standard screening questionnaires used by NHS Talking Therapies.

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| Q1 | A patient completes the PHQ-9 | patient3: 7, 1; answer `2` (Several days) to questions 1 to 8 and `1` (Not at all) to question 9 | Each question shows as `PHQ-9 question 1 of 9: ...`; then `Your PHQ-9 score is 8 out of 27: Mild.` and the not-a-diagnosis note; no crisis contacts | `test_completing_shows_the_score_and_band`, *patient: questionnaires, ...* | Pass |
| Q2 | A patient completes the GAD-7 | patient4: 7, 2; answer `4` (Nearly every day) to all 7 | `Your GAD-7 score is 21 out of 21: Severe.` | band boundary tests in `test_screening.py` | Pass |
| Q3 | Crisis contacts for PHQ-9 question 9 | patient4: 7, 1; answer `1` to questions 1 to 8 and `3` to question 9 | The score, then the crisis contacts: 999, NHS 111 and Samaritans 116 123 | `test_crisis_contacts_shown_for_phq9_question_9`, *patient: questionnaires, ...* | Pass |
| Q4 | One of each per day: asks before replacing | After Q1, patient3: 7, 1, then 2 (Keep); then 7, 1, 1 (Replace) and answer `1` to all | Keep changes nothing; Replace saves the new result (`0 out of 27: Minimal`) as today's only PHQ-9 | `test_asks_before_replacing_today_and_keep_changes_nothing`, `test_same_day_result_is_replaced` | Pass |
| Q5 | Cancelling part-way saves nothing | patient6: 7, 2; answer two questions, then `0` | `Questionnaire cancelled: nothing was saved.` | `test_cancel_part_way_returns_none` | Pass |
| Q6 | A patient sees their past results | patient1: 7, 3; then patient6: 7, 3 | Amelia's sample results, oldest first, e.g. `PHQ-9  6/27  Mild`; patient6: `You have not completed any questionnaires yet.` | `test_past_results_screen` | Pass |
| Q7 | The MHWP sees scores and trends | After Q2 and Q4, mhwp2: 1 | PHQ-9 and GAD-7 columns in the table (`0 (Minimal)`, `21 (Severe)`), and each patient's history with the change, e.g. `PHQ-9: 7 (Mild) on 18 Nov -> 13 (Moderate) on 02 Dec, up 6` | `test_dashboard_shows_questionnaire_scores_and_history` | Pass |
| Q8 | Deleting a patient removes their results | Admin: 3, 7 (Mohammed Khan), 1 | `Mohammed Khan was deleted.`; none of his results remain | `test_results_oldest_first_and_removed_on_delete` | Pass |

## Wellbeing alerts (extra feature)

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| W1 | Urgent alert for PHQ-9 question 9 | patient1: 7, 1; answer `1` to questions 1 to 8, `2` to question 9 | Crisis contacts, then `...your MHWP and your emergency contact have been told.`; mhwp1 gets `URGENT Wellbeing alert: Amelia Hughes`; the emergency contact gets `Please check on Amelia` | `test_urgent_alert_also_emails_the_emergency_contact` | Pass |
| W2 | Alert for a severe score | patient3: 7, 2; answer `4` to all 7 | `...your MHWP has been told.`; mhwp2 is emailed, the emergency contact is not | `test_severe_score_alerts_the_mhwp_but_mild_does_not` | Pass |
| W3 | Alert for three very low moods in a row | patient2 (very low on the last two days in the sample data): 2, 1 | `Your mood has been very low for a few days.`; mhwp1 is emailed | `test_three_very_low_moods_alert_the_mhwp`, *a third very low mood ...* | Pass |
| W4 | No MHWP: the admin is told | patient6 (unallocated): 7, 2; answer `4` to all 7 | `...the TherapyLink admin has been told.`; the admin is emailed | `test_admin_told_when_there_is_no_enabled_mhwp` | Pass |
| W5 | The MHWP sees and reviews alerts | After W1 and W3, mhwp1: 1; then 4, 1, 1 | The dashboard lists `Wellbeing alerts not yet reviewed (2)`; each is marked reviewed until `There are no wellbeing alerts to review.` | `test_describe_and_review_menu`, *a third very low mood ...* | Pass |
| W6 | No repeat alert on the same day | After W2, patient3 does the GAD-7 again (Replace) with the same answers | The patient is still told; no second email | `test_same_reason_only_once_a_day` | Pass |

## Persistence

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| S1 | Every change survives closing and reopening the app | Make one change of each kind (details, mood, journal, booking, confirmation, note, condition, allocation, disable, delete), quit with `0`, start again | Every change is still there | *patient: changes survive a restart, ...* and the scenarios that follow it | Pass |

## Data integrity

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| D1 | Names must be realistic | patient1: 1; try `A`, `Amelia2`, then 31 letters | `Your name must be between 2 and 30 characters. Please try again.`; `Your name can only include letters, spaces, hyphens, and apostrophes. Please try again.` | none | Pass |
| D2 | Emails must be realistic | patient1: 1, Enter twice; try `amelia`, `a@b@c.com`, `amelia @x.com`, `@x.com`, `amelia@x` | `Your email must have exactly one '@'.`, `Your email cannot contain spaces. Please try again.`, `Invalid email. Please try again.`, `Invalid domain. Please try again.` | none | Pass |
| D3 | Impossible dates are refused | As P11, plus `29/02/2027` | `Enter a real date as DD/MM/YYYY.` | `test_fake_date_rejected` | Pass |
| D4 | Conditions only from the predefined list | mhwp1: 3, a patient, 1 | Only the ten listed conditions can be chosen; anything else is a menu error | none | Pass |

## Implementation and installation

| ID | Requirement | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| I1 | Runs on core Python 3.13 with no installs or setup | On a machine with only Python 3.13, unzip and run `python3 main.py` (`py main.py` on Windows) | The app starts and creates its sample data | GitHub runs everything on Ubuntu and Windows with Python 3.13 | Pass on GitHub's fresh Ubuntu and Windows machines (Python 3.13); a separate clean-machine install is not yet checked |
| I2 | Usage help | `python3 main.py --help`; `python3 main.py --nonsense` | The usage text; `Unknown option: --nonsense` then the usage text | *--help shows the usage*, *an unknown option shows the help* | Pass |
| I3 | Reset to the sample data | `python3 main.py --reset`, type `no`; then again, type `yes` | `Reset cancelled: nothing was changed.`; `All data has been reset to the sample data.` | *--reset restores the sample data* | Pass |
| I4 | Works from any folder | From another folder, run `python3 <path>/main.py` | The same data is used; no `data` folder is created in the current folder | checked at the end of the walkthrough | Pass |

## Edge cases

| ID | Case | Steps | Expected | Automated | Result |
|---|---|---|---|---|---|
| E1 | Empty input, spaces only, letters or a huge number at a menu | patient1: press Enter, type spaces, `abc`, `99999999999` | `Please enter a number from 0 to 7.` and the same menu prompt again | *patient: every feature, and bad menu input* | Pass |
| E2 | Ctrl+C, or the input ending mid-session | At any prompt press Ctrl+C | `Thank you for using TherapyLink.`; no traceback | *input ending mid-session closes cleanly* | Pass |
| E3 | A data file is corrupt | Quit, write `{this is not json` into `data/moods.json`, start again | `Warning: the moods data could not be read, so it has been reset. It was kept as moods.json.broken-<date>-<time> in the data folder.`; the app works | *a corrupt data file is backed up and reset* | Pass |
| E4 | The data folder is deleted | Quit, delete `data/`, start again | `First run: sample users and data have been created.` | *first run creates the sample data, ...* | Pass |
| E5 | Two patients book the same slot | As P10 | The second is refused | `test_double_booking_rejected` | Pass |
| E6 | A past appointment cannot be confirmed or cancelled | Unit tests only (the menus only list upcoming ones) | `That appointment has already passed.` | `test_cannot_confirm_past`, `test_cannot_cancel_past`, `test_earlier_today_is_not_upcoming` | Pass |
| E7 | A user deleted while logged in elsewhere | Open two terminals. In one, log in as patient5; in the other, the admin deletes Ella O'Brien (3, 8, 1). Back in the first, choose any option | `Your account no longer exists, so you have been logged out.` | none | Pass |
| E8 | Nothing unexpected reaches the user as a traceback | Run every row above | No `Traceback` or `Something went wrong` anywhere; `data/app.log` has no `ERROR` lines | the walkthrough fails on either | Pass |
