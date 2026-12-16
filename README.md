# TherapyLink

A command-line mental health management system for COMP0066. Patients, mental health and wellbeing practitioners (MHWPs) and an admin log in to track moods, keep a journal, find meditation exercises, book appointments and manage patient records.

## Features

- **Patients** edit their details, record a daily mood on a six-colour scale with a comment, keep a journal, search meditation and relaxation exercises, book and cancel appointments on their MHWP's calendar, read emails about their bookings, and complete the PHQ-9 (depression) and GAD-7 (anxiety) questionnaires, with crisis contacts shown straight away if an answer suggests a risk of self-harm.
- **MHWPs** see a dashboard of their patients with a 14-day mood chart and PHQ-9 and GAD-7 scores and trends for each, a four-week calendar, appointment requests to confirm or cancel, and an inbox. They add conditions (from a fixed list) and notes to their patients' records.
- **Wellbeing alerts**: a risky PHQ-9 answer, a severe score or three very low moods in a row alert the patient's MHWP (or the admin, if they have none); urgent alerts also email the emergency contact. MHWPs see alerts on their dashboard and mark them as reviewed.
- **Anyone** can register as a patient or MHWP; new patients wait for the admin to allocate them an MHWP.
- **The admin** allocates patients to MHWPs; edits, deletes, disables and re-enables patients and MHWPs; and sees a summary that includes each MHWP's confirmed bookings this week.

Every change is saved straight away. Bad input gets a short message and the question again, never a traceback. Emails are simulated: they arrive in the app's inbox and are also written to `data/outbox/`. Colours and line-drawing characters are used when the terminal supports them; otherwise output is plain text.

The PHQ-9 and GAD-7 were developed by Drs Robert L. Spitzer, Janet B.W. Williams, Kurt Kroenke and colleagues, with an educational grant from Pfizer Inc.; no permission is required to reproduce them. They screen for symptoms and do not give a diagnosis.

## Running

Requires Python 3.13 or later, with nothing else to install. From the `therapylink` folder:

```
python3 main.py           start TherapyLink
python3 main.py --reset   replace all saved data with the sample data
python3 main.py --help    show the help
```

Choose `1` to log in or `2` to register. Sample logins: `admin`, `patient1` to `patient6` and `mhwp1` to `mhwp3`, all with an empty password (just press Enter).

The first run creates realistic sample data in a `data/` folder next to `main.py`; errors are logged to `data/app.log`.

## Docs

- [`docs/plan.md`](docs/plan.md): the starting plan: decisions, required features, roles, timeline and submission
- [`docs/architecture.md`](docs/architecture.md): how the code fits together: flow, modules, data files, shared functions and rules
- [`docs/testing.md`](docs/testing.md): the test checklist (every line of the brief, plus edge cases) and its results

## Contributing

1. GitHub issues are assigned to each member: check the Issues tab for your name.
2. Pull `main`, then make a branch for the issue: e.g. `git switch -c 7-mood-tracker`.
3. Commit small and often.
4. Before opening a pull request, run the checks (GitHub also runs them on every pull request):

   ```
   python3 -m unittest discover    unit tests
   python3 tests/smoke_test.py     a walkthrough of every role
   python3 -m pycodestyle .        PEP 8 (install once: python3 -m pip install pycodestyle)
   ```

5. Open a pull request with `Closes #7` in the description. Someone else tests it before it is merged.
6. Never commit directly to `main`.
