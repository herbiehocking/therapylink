# TherapyLink

A command-line mental health management system for patients, mental health and wellbeing practitioners (MHWPs) and an admin, built for COMP0066.

## Features

**Patients** edit their details, record a daily mood on a six-colour scale with a comment, keep a journal, search meditation and relaxation exercises, book and cancel appointments on their MHWP's calendar, read booking emails, and complete the PHQ-9 (depression) and GAD-7 (anxiety) questionnaires.

**MHWPs** see a dashboard of their patients (14-day mood chart, questionnaire scores and trends), a four-week calendar, appointment requests to confirm or cancel, and an inbox. They add conditions (from a fixed list) and notes to their patients' records.

**The admin** allocates patients to MHWPs; edits, disables, re-enables and deletes users; and sees a summary including each MHWP's confirmed bookings this week.

**Wellbeing alerts**: a risky PHQ-9 answer, a severe score or three very low moods in a row alert the patient's MHWP (or the admin, if they have none). Urgent alerts also email the emergency contact, and the patient is shown crisis contacts.

**Registration**: anyone can register as a patient or MHWP; new patients wait for the admin to allocate them.

Everything is saved straight away, and bad input is asked again, never a traceback. Emails are simulated in the app's inbox and in `data/outbox/`. Colours and lines are used when the terminal supports them; otherwise output is plain text.

The PHQ-9 and GAD-7 were developed by Drs Robert L. Spitzer, Janet B.W. Williams, Kurt Kroenke and colleagues, with an educational grant from Pfizer Inc.; no permission is required to reproduce them. They screen for symptoms and do not diagnose.

## Running

Needs Python 3.13 or later and nothing else. From the project folder:

```
python3 main.py           start TherapyLink
python3 main.py --reset   replace all saved data with the sample data
python3 main.py --help    show the help
```

Choose `1` to log in or `2` to register. Sample logins: `admin`, `patient1` to `patient6` and `mhwp1` to `mhwp3`, all with an empty password (press Enter).

The first run creates sample data in `data/` next to `main.py`; errors are logged to `data/app.log`.

## Docs

[`docs/plan.md`](docs/plan.md): the starting plan (decisions, required features, roles, timeline, submission)

[`docs/architecture.md`](docs/architecture.md): how the code fits together (flow, modules, data, shared functions, rules)

[`docs/testing.md`](docs/testing.md): the test checklist and its results

## Contributing

1. Find your issue in the Issues tab.
2. Branch from an up-to-date `main`, e.g. `git switch -c 7-mood-tracker`.
3. Commit small and often.
4. Run the checks before opening a pull request (GitHub runs them too):

   ```
   python3 -m unittest discover    unit tests
   python3 tests/smoke_test.py     a walkthrough of every role
   python3 -m pycodestyle .        PEP 8 (install once: python3 -m pip install pycodestyle)
   ```

5. Open a pull request with `Closes #7`; someone else tests it before it is merged.
6. Never commit directly to `main`.
