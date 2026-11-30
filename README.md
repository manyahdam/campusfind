# CampusFind

[![Tests](https://github.com/manyahdam/campusfind/actions/workflows/tests.yml/badge.svg)](https://github.com/manyahdam/campusfind/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.13-1F6F8B)
![Flask](https://img.shields.io/badge/flask-3.0-1A3A56)
![Coverage](https://img.shields.io/badge/coverage-91%25-1E6B34)

**A campus lost-and-found portal.** One searchable register of found items, and a
rule-based process that gets each item back to its real owner, from *“I found a wallet”*
to *“it’s back with its owner”*.

Software Engineering semester project · [Course code] · [Semester]

![Officer reviewing claims](docs/screenshots/review-claims.png)

## Features

- **Report** a found item with a private identifying detail that only officers can see
- **Search** by keyword, category, place and date, with paged results
- **Claim** an item; the officer compares your description with the private detail
- **Hand-over desk** with a campus-ID check, and a full history of every item
- **Time-based rules** run by themselves: approvals lapse after 7 days, unclaimed items expire after 30
- **Accounts:** two roles, officer account management, and password reset at the office desk

| Member: search | Officer: desk |
|---|---|
| ![Search](docs/screenshots/search.png) | ![Officer desk](docs/screenshots/officer-desk.png) |

## Quick start

```bash
cd app
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/flask --app campusfind seed              # demo accounts and items
.venv/bin/flask --app campusfind run --port 5050   # http://localhost:5050
```

| Role | E-mail | Password |
|---|---|---|
| Officer | officer@campus.edu | officer123 |
| Member | ayse@campus.edu | student123 |
| Member | mehmet@campus.edu | student123 |

More detail, including the test commands: [`app/README.md`](app/README.md).

## Engineering

| | |
|---|---|
| **Architecture** | Layered monolith: Flask routes → service layer → SQLAlchemy models ([diagram](uml/5_architecture.png)) |
| **Design patterns** | Service Layer (each business rule lives once), State as a transition table |
| **Requirements** | 12 functional, 7 non-functional, 9 business rules, with user stories and acceptance criteria |
| **Testing** | Unit, integration and browser (Playwright) tests, 91% coverage, run on every push |
| **Process** | Incremental delivery in three increments, tracked with issues and milestones |

UML: [use case](uml/1_use_case.png) · [activity](uml/2_activity_claim.png) ·
[class](uml/3_class.png) · [sequence](uml/4_sequence_approve.png) · [architecture](uml/5_architecture.png)

## Repository layout

```
app/            Flask application and tests
report/         project report (.docx) and the scripts that build it
uml/            UML diagrams (SVG + PNG)
presentation/   slides (PDF and HTML)
docs/           screenshots
```

## Team

| Member | Main responsibility |
|---|---|
| Rojhat İsmet Kayık (250113011124) | Requirements, architecture, implementation, automated tests and CI |
| Mehmet Emre Altıntaş (250113011128) | Requirements validation, usability testing, report |
| AIBIBULA XIALIPAER (230101011031) | System testing and evaluation, slides and demo script |

See [CONTRIBUTING.md](CONTRIBUTING.md) for how we work.
