# TherapyLink

A command-line mental health management system for COMP0066. Patients, mental health and wellbeing practitioners (MHWPs) and an admin log in to track moods, keep a journal, find meditation exercises, book appointments and manage patient records.

## Docs

- [`docs/plan.md`](docs/plan.md): deadline, decisions, required features, roles and timeline
- [`docs/architecture.md`](docs/architecture.md): flow, modules, data files, shared functions, rules and edge cases
- [`docs/testing.md`](docs/testing.md): the test checklist, one row per line of the brief plus the edge cases, with results

## Running

Requires Python 3.13 or later, with nothing else to install. From the `therapylink` folder:

```
python3 main.py           start TherapyLink
python3 main.py --reset   replace all saved data with the sample data
python3 main.py --help    show the help
```

Logins: `admin`, `patient1` to `patient6` and `mhwp1` to `mhwp3`, all with an empty password (just press Enter).

The first run creates realistic sample data in a `data/` folder next to `main.py`. Everything is saved straight away, and errors are logged to `data/app.log`.

## Contributing

1. GitHub issues are assigned to each member: check the Issues tab for your name.
2. Pull `main`, then make a branch for the issue: e.g. `git switch -c 7-mood-tracker`.
3. Commit small and often.
4. Before opening a pull request, run the checks: `python3 -m unittest discover`, `python3 tests/smoke_test.py` and `python3 -m pycodestyle .` (PEP 8; install it once with `python3 -m pip install pycodestyle`). GitHub runs all three on every pull request.
5. Open a pull request with `Closes #7` in the description. Someone else tests it before it is merged.
6. Never commit directly to `main`.

## Submission

- One `group02.zip` (50MB max) on Moodle, containing every `.py` file and a 5 to 7 minute `.mp4`: part 1 installs the app, part 2 demonstrates every feature (not the code).
- Each member submits their own IPAC form on Moodle. Late IPAC forms are penalised.
