# CampusFind — campus lost-and-found portal

Flask + SQLite web app for the Software Engineering semester project.
Design documents: `../report/LostAndFound_Report.docx`, diagrams in `../uml/`.

## Run it

```bash
cd app
python3 -m venv .venv                              # once
.venv/bin/python -m pip install -r requirements.txt  # once
.venv/bin/flask --app campusfind seed              # demo data (once)
.venv/bin/flask --app campusfind run --port 5050   # open http://localhost:5050
```

Windows: use `.venv\Scripts\flask` instead of `.venv/bin/flask`.

Demo accounts (created by `seed`):

| Role    | E-mail               | Password    |
|---------|----------------------|-------------|
| Officer | officer@campus.edu   | officer123  |
| Member  | ayse@campus.edu      | student123  |
| Member  | mehmet@campus.edu    | student123  |

### Daily job (time-based rules BR5, BR6)

The app runs it **by itself**: the first request after 24 hours lapses uncollected
approvals and expires unclaimed items. The Officer desk shows when it last ran, and
has a button to run it now (handy in the demo).

On a real server with little traffic, also schedule the command, e.g. with cron:

```
0 3 * * *  cd /path/to/app && .venv/bin/flask --app campusfind maintenance
```

Set `FLASK_MAINTENANCE_INTERVAL_HOURS=0` to turn the automatic run off.

To start from an empty database, delete `instance/campusfind.db`.

## Tests

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q --cov=campusfind     # with coverage report
```

## Code map (layers from report Section 5)

| Layer | Files |
|---|---|
| Presentation | `campusfind/auth.py`, `items.py`, `claims.py`, `officer.py`, `templates/` |
| Business | `campusfind/services/` — `ItemService`, `ClaimService`, `UserService` |
| Data access | `campusfind/models.py` — User, Item, Claim, ItemEvent, status state machine |
| CLI | `campusfind/cli.py` — `seed`, `maintenance` |

## Increments

- [x] **Increment 1** — accounts and roles, report found item, officer confirms receipt, search, expiry job
- [x] **Increment 2** — claims, officer review (approve/reject), BR1–BR4, BR9
- [x] **Increment 3** — hand-over desk with ID check (BR7), 7-day lapse (BR6), officer accounts (FR12), maintenance button, performance + coverage tests
