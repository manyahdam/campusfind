# Working on CampusFind

How our team works in this repository (report Section 3, process).

## Workflow

1. **Every task is an issue.** Use the *User story* or *Bug report* template and add the
   increment milestone and a label.
2. **One branch per issue:** `feature/12-search-paging`, `fix/15-title-block`.
3. **Commit in small steps.** Imperative subject line under ~60 characters
   ("Add paging to search results"), then a short body explaining *why*.
4. **Open a pull request** using the template, with `Closes #<issue>`.
   GitHub Actions runs all tests; a red build is not merged.
5. **Another team member reviews** before merging into `main`.

## Running locally

See [`app/README.md`](app/README.md). In short:

```bash
cd app
python3 -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m playwright install chromium     # for the browser tests
.venv/bin/python -m pytest -q
```

## Code rules

- Business rules live **once**, in `app/campusfind/services/` (Service Layer pattern).
- Item status only changes through `Item.change_status()` (transition table in `models.py`).
- Every rule gets a test, including both sides of its boundary (e.g. 7 days − 1 min and + 1 min).
- The private detail of an item must never reach a non-officer page (NFR3).

## Labels

| Label | Meaning |
|---|---|
| `type: feature` / `type: bug` / `type: docs` / `type: test` | kind of work |
| `area: claims` / `area: items` / `area: accounts` / `area: officer` | part of the system |
| `priority: must` / `priority: should` / `priority: could` | MoSCoW from the requirements |
