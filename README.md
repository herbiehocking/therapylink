# TherapyLink

A command-line mental health management system for COMP0066. Patients, mental health and wellbeing practitioners (MHWPs) and an admin log in to track moods, keep a journal, find meditation exercises, book appointments and manage patient records.

## Docs

- [`docs/plan.md`](docs/plan.md): deadline, decisions, required features, roles and timeline
- [`docs/architecture.md`](docs/architecture.md): flow, modules, data files, shared functions, rules and edge cases

## Running

Requires core Python only (plus NumPy and Pandas, which the assessor's machine has).

```
python3 main.py
```

Logins: `admin`, `patient1`, `patient2`, ..., `mhwp1`, `mhwp2`, ..., all with an empty password.

## Contributing

1. GitHub issues are assigned to each member: check the Issues tab for your name.
2. Pull `main`, then make a branch for the issue: e.g. `git switch -c 7-mood-tracker`.
3. Commit small and often.
4. Open a pull request with `Closes #7` in the description. Someone else tests it before it is merged.
5. Never commit directly to `main`.

## Submission

- One `group02.zip` (50MB max) on Moodle, containing every `.py` file and a 5 to 7 minute `.mp4`: part 1 installs the app, part 2 demonstrates every feature (not the code).
- Each member submits their own IPAC form on Moodle. Late IPAC forms are penalised.
