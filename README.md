# Replenishment and Assortment Planning for a Shelf-Constrained Retail Point, with an LLM Analyst

A university Interdisciplinary Project developing a decision-support system for
a small retail point. The planned system combines historical sales data with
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
- Analytical modules: primarily Python (pending integration).

## Architecture

The modular monorepo separates IE methodology/formulation, CENG-1 software
implementation and data storage, and CENG-2 analytical integration. Documented
contracts and adapters connect these contributions to the existing dashboard.
Mock outputs support interface development while real components are pending.
See the [system overview](docs/architecture/system-overview.md).

## Repository structure

```text
backend/                  FastAPI application, migrations, ingestion, and tests
frontend/                 React dashboard prototype with four mock-data screens
modules/ie1/              Forecasting methodology and evaluation contributions
modules/ie2/              Assortment/replenishment formulation and analysis
modules/scenario-engine/  Preserved optional scenario work and migration guidance
data/                     Curated workbook plus raw and processed data locations
docs/                     Architecture, contracts, database, API, decisions
scripts/                  Reserved for shared development and data scripts
tests/                    Reserved for system and cross-module tests
```

## Current status

The repository provides the initial CENG-1 data platform and a frontend prototype:

- A reproducible import validates the curated workbook for machine 9561, creates
  canonical weekly sales, and loads the migrated PostgreSQL schema. FastAPI
  exposes the historical [read API](docs/api/api-design.md) and `GET /health`.
- The [weekly forecasting CLI](docs/forecasting.md) evaluates Holt-Winters and
  Gradient Boosting and stores evaluation and future predictions for the read API.
- The [assortment CLI](docs/optimization.md) compares Greedy and Dynamic Programming
  on shared inputs and saves results for the optimization read API. The
  workbook-backed demonstration uses provisional assumptions.
- The frontend has four primary screens guided by the simplified mockups:
  Overview, Products & Data, Planning, and AI Analyst. Planning contains Demand
  Forecast, Assortment Optimization, (s,S) Replenishment, and the optional
  Scenario Sandbox. Charts, tables, and local interactions use frontend-only
  demo data.
- Frontend fixtures and TypeScript view models do not define API contracts,
  database fields, a final dataset, or domain rules. The UI runs without the
  backend. Dashboard and downstream analytical integrations remain pending.

The historical source is the [curated 9561 workbook](data/reference/Otomat_9561_Veri_Seti.xlsx),
prepared from the Conlon & Mortimer replication package. Its
[profile](docs/data/dataset-profile.md) and [dictionary](docs/data/data-dictionary.md)
document the available fields and quality limitations. IE-2 approval of
assortment inputs and the exact `(s,S)` replenishment policy remains pending.

## Getting started

Prerequisites: Python 3.11+ and Node.js 20.19+ (20.x) or 22.12+, with npm.
PostgreSQL is required for historical data endpoints. The frontend demo and
`/health` can run independently.

### Backend

From the repository root, using PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
# Create the dedicated database and set DATABASE_URL first.
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m app.services.ingestion
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Use a command that resolves to Python 3.11+ for environment creation; on Windows,
`py -3` may be used instead of `python`. On macOS/Linux, use `python3` to create
the environment and `.venv/bin/python` for subsequent commands. Activation is
not required.

See the [backend setup guide](backend/README.md) for PostgreSQL configuration.

Health endpoint: <http://127.0.0.1:8000/health>.
Interactive API documentation: <http://127.0.0.1:8000/docs>.

### Frontend

In a separate terminal, from the repository root:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open <http://127.0.0.1:5173>. Use `npm` instead of `npm.cmd` on macOS/Linux.
The frontend demo works independently of the backend.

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

Next, review the forecasting settings and results with IE-1 and confirm inputs
and rules for assortment and replenishment with IE-2. The
[roadmap](docs/planning/ceng1-roadmap.md) describes the handoffs.
