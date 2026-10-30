# Replenishment and Assortment Planning for a Shelf-Constrained Retail Point, with an LLM Analyst

A university Interdisciplinary Project developing a decision-support system for
a small retail point. The planned system combines historical sales data with
demand forecasting, shelf-constrained assortment and replenishment planning,
scenario analysis, and an LLM analytics assistant.

## Team responsibilities

| Team member | Responsibility |
| --- | --- |
| CENG-1 | Common database, data pipeline, backend/REST API, main dashboard, reporting, integration adapters |
| IE-1 | Demand forecasting, assortment/shelf optimization, replenishment planning |
| IE-2 | LLM analyst and natural-language analytics |
| CENG-2 | Scenario engine, historical replay/simulation, parameter sweeps, experiment registry and comparison |

## Technology stack

- Frontend: React, Vite, TypeScript.
- Backend: Python, FastAPI.
- Database: PostgreSQL (planned).
- Analytical modules: primarily Python (pending integration).

## Architecture

The repository is a modular monorepo with a shared platform and independently
owned analytical modules. Integration uses explicit contracts and adapters so
module internals can evolve independently. Temporary mock adapters are planned
once contracts are agreed, allowing platform work to continue before real
providers are available. See the [system overview](docs/architecture/system-overview.md).

## Repository structure

```text
backend/                  FastAPI application and backend tests
frontend/                 React dashboard prototype with six mock-data screens
modules/ie1/              Forecasting and planning module area
modules/ie2/              LLM analytics module area
modules/scenario-engine/  Scenario engine module area
data/                     Raw and processed dataset locations
docs/                     Architecture, contracts, database, API, decisions
scripts/                  Reserved for shared development and data scripts
tests/                    Reserved for system and cross-module tests
```

## Current status

The repository currently provides a backend skeleton and a frontend prototype:

- The backend implements `GET /health`, returning `{"status":"ok"}`, with an
  automated test. This checks process liveness only.
- The frontend implements the six design-reference screens: Overview,
  Products & Inventory, Demand Forecast, Assortment & Replenishment,
  Scenario Analysis, and AI Analyst. Shared navigation, responsive layouts,
  charts, tables, and local interactions use frontend-only demo data.
- Frontend fixtures and TypeScript view models do not define API contracts,
  database fields, a final dataset, or domain rules. The UI runs without the
  backend; analytical calculations and real integrations remain pending.
- Database connectivity, data ingestion, and analytical modules are not yet
  implemented or integrated.

Dataset selection, product scope, the database schema, module contracts, and
domain definitions remain pending team agreement. Details are tracked in
[open decisions](docs/decisions/open-decisions.md).

## Getting started

Prerequisites: Python 3.11+ and Node.js 20.19+ (20.x) or 22.12+, with npm.
The current skeleton requires no PostgreSQL instance, API keys, or `.env` file.

### Backend

From the repository root, using PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Use a command that resolves to Python 3.11+ for environment creation; on Windows,
`py -3` may be used instead of `python`. On macOS/Linux, use `python3` to create
the environment and `.venv/bin/python` for subsequent commands. Activation is
not required.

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

- [System overview](docs/architecture/system-overview.md) and [architectural principles](docs/architecture/principles.md)
- Integration contracts: [IE-1](docs/contracts/ie1-contract.md), [IE-2](docs/contracts/ie2-contract.md), [CENG-2](docs/contracts/ceng2-contract.md)
- [Database concepts](docs/database/schema.md) and [data workflow](data/README.md)
- [API design](docs/api/api-design.md)
- [Architecture decisions](docs/decisions/) and [open decisions](docs/decisions/open-decisions.md)
- Component guides: [backend](backend/README.md), [frontend](frontend/README.md), [CENG-2 migration](modules/scenario-engine/README.md)

The next development step is to confirm module contracts and the dataset with
the team before implementing domain-specific functionality.
