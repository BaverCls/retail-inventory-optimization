# Replenishment and Assortment Planning for a Shelf-Constrained Retail Point, with an LLM Analyst

A university Interdisciplinary Project developing a decision-support system for
a small retail point. The system combines historical sales data with
demand forecasting, shelf-constrained assortment and replenishment planning,
and an LLM analytics assistant.

The finalized Progress Report No. 1 defines an academic, reproducible prototype
for one retail location and approximately 20–30 products. Scenario analysis is
optional supporting work; practical feasibility takes priority over production
deployment or a complex interface.

## Team responsibilities

| Team member | Responsibility |
| --- | --- |
| IE-1 | Problem definition, literature review, forecasting methodology and evaluation |
| IE-2 | Assortment formulation, replenishment planning, operational performance analysis |
| CENG-1 | Preprocessing, implementation of agreed forecasting/optimization methods, database management, supporting backend/frontend |
| CENG-2 | LLM-assisted analytics, Text-to-SQL, system integration and testing |

## Technology stack

- Frontend: React, Vite, TypeScript.
- Backend: Python, FastAPI.
- Database: PostgreSQL with SQLAlchemy and Alembic.
- Analytical modules: Python, with saved results published to PostgreSQL.

## Architecture

The modular monorepo separates IE methodology/formulation, CENG-1 software
implementation and data storage, and CENG-2 analytical integration. Documented
contracts and adapters connect these contributions to the existing dashboard.
The dashboard reads historical observations and saved analytical results
through FastAPI.
See the [system overview](docs/architecture/system-overview.md).

## Repository structure

```text
backend/                  FastAPI application, migrations, ingestion, and tests
frontend/                 React dashboard for historical data and planning results
modules/ie1/              Forecasting methodology and evaluation contributions
modules/ie2/              Assortment/replenishment formulation and analysis
modules/scenario-engine/  Preserved optional scenario work and migration guidance
data/                     Curated workbook plus raw and processed data locations
docs/                     Architecture, contracts, database, API, decisions
scripts/                  Reserved for shared development and data scripts
tests/                    Reserved for system and cross-module tests
```

## Current status

The core modules are integrated in one FastAPI and React application backed by
PostgreSQL.

- A reproducible import validates the curated workbook for machine 9561, creates
  canonical weekly sales, and loads the migrated PostgreSQL schema. FastAPI
  exposes the historical [read API](docs/api/api-design.md) and `GET /health`.
- The [weekly forecasting CLI](docs/forecasting.md) evaluates Holt-Winters and
  Gradient Boosting and stores evaluation and future predictions for the read API.
- The [assortment CLI](docs/optimization.md) compares Greedy and Dynamic Programming
  on shared inputs and saves results for the optimization read API. The
  workbook-backed demonstration uses provisional assumptions.
- The 32-slot assortment and `(s,S)` replenishment tabs show the published IE-2
  plan. The earlier 20-slot comparison stays available as a labeled prototype.
- AI Analyst turns a question into a bounded read-only query and shows the
  returned rows. It requires `GEMINI_API_KEY`. Written explanations of the rows
  and live Gemini verification remain open.
- Scenario Sandbox, under Planning, shows saved simulation results.

The historical source is the [curated 9561 workbook](data/reference/Otomat_9561_Veri_Seti.xlsx),
prepared from the Conlon & Mortimer replication package. Its
[profile](docs/data/dataset-profile.md) and [dictionary](docs/data/data-dictionary.md)
document the available fields and quality limitations. IE-2 approved the
assortment and replenishment results and their assumptions on 2026-12-20.
[IE-2 contract](docs/contracts/ie2-contract.md)

## Getting started

Prerequisites: Python 3.11+ and Node.js 20.19+ (20.x) or 22.12+, with npm.
The dashboard requires FastAPI and a migrated, loaded PostgreSQL database.
`/health` reports FastAPI process liveness independently.

### Backend

From the repository root, using PowerShell:

```powershell
$env:UVICORN_PORT = "8001"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1
```

For a new environment or an empty dedicated database, use the full setup:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
# Create the dedicated database and set DATABASE_URL first.
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m app.services.ingestion
$env:UVICORN_PORT = "8001"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1
```

Use a command that resolves to Python 3.11+ for environment creation; on Windows,
`py -3` may be used instead of `python`. On macOS/Linux, use `python3` to create
the environment and `.venv/bin/python` for subsequent commands. Activation is
not required.

See the [backend setup guide](backend/README.md) for PostgreSQL configuration.
Set `GEMINI_API_KEY` in the ignored root `.env` to enable AI Analyst.

For port 8001, [health](http://127.0.0.1:8001/health) and
[interactive API documentation](http://127.0.0.1:8001/docs) are available.

### Frontend

In a separate terminal, from the repository root:

```powershell
cd frontend
npm.cmd ci
$env:API_PROXY_TARGET = "http://127.0.0.1:8001"
npm.cmd run dev
```

Open <http://127.0.0.1:5173>. Use `npm` instead of `npm.cmd` on macOS/Linux.
Pair `UVICORN_PORT` with `API_PROXY_TARGET` when choosing another backend port.
The [frontend guide](frontend/README.md) covers persistent local overrides.

### Validation

Backend test, from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
```

Frontend production build, from `frontend/`: `npm.cmd run build`. This includes
TypeScript validation; `npm.cmd run typecheck` is also available separately.

## Documentation

- [Methodology](docs/methodology.md) and [literature review](docs/literature-review.md)
- [Implementation status](docs/planning/status.md) and [CENG-1 roadmap](docs/planning/ceng1-roadmap.md)
- [System overview](docs/architecture/system-overview.md) and [architectural principles](docs/architecture/principles.md)
- Integration contracts: [IE-1](docs/contracts/ie1-contract.md), [IE-2](docs/contracts/ie2-contract.md), [CENG-2](docs/contracts/ceng2-contract.md)
- [Database concepts](docs/database/schema.md) and [data workflow](data/README.md)
- [API design](docs/api/api-design.md)
- [Assortment optimization](docs/optimization.md)
- [Architecture decisions](docs/decisions/) and [open decisions](docs/decisions/open-decisions.md)
- Component guides: [backend](backend/README.md), [frontend](frontend/README.md), [optional scenario migration](modules/scenario-engine/MIGRATION.md)

Remaining work is listed in the [implementation status](docs/planning/status.md#next-work).
