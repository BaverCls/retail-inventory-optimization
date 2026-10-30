# System overview

Status: Initial skeleton. Primary platform owner: CENG-1.

The project is a decision-support system for a single retail point. The proposal
suggests approximately 20–30 products; the final product scope is **TBD**, not a
fixed limit. The dataset, domain fields, analytical contracts, and business rules
are also **TBD**.

## Conceptual flow

```text
Retail dataset
      |
CENG-1 reproducible data pipeline (future)
      |
PostgreSQL (planned; schema TBD)
      |
CENG-1 FastAPI backend / application services
      |-- adapter --> IE-1: forecasting, assortment, replenishment
      |-- adapter --> IE-2: LLM analysis and explanations
      |-- adapter --> CENG-2: scenarios, replay, experiments
      |
React dashboard
```

This diagram is conceptual, not a deployment or mandatory HTTP-call diagram.
Prefer direct Python integration in the same runtime where appropriate; use
REST/JSON only when an explicit service boundary is useful. Invocation methods
remain **TBD** in the contracts. No service topology is committed here.

## Ownership and layers

| Area | Owner | Responsibility |
| --- | --- | --- |
| `backend/`, `frontend/`, `data/`, shared `docs/` | CENG-1 | Common database, ingestion, API, main dashboard, reporting, integration |
| `modules/ie1/` | IE-1 | Forecasting, assortment/shelf optimization, replenishment |
| `modules/ie2/` | IE-2 | LLM analyst, natural-language analytics, possible Text-to-SQL |
| `modules/scenario-engine/` | CENG-2 | Scenarios, historical replay, simulation, sweeps, experiments/comparison |

Backend routes handle HTTP; schemas describe confirmed request/response shapes;
services hold CENG-1 application logic; models/db reserve persistence concerns;
integrations translate agreed contracts to module public interfaces. Services
must never import another student's implementation internals.

Currently only `GET /health` is implemented. The database is not connected and no
domain persistence models, ingestion transformations, business APIs, or analytical
algorithms exist. Reserved package locations are intentionally empty of domain
logic. Health reports process liveness, not database or module readiness.

## Contract-first integration

1. The module owner supplies/approves inputs, outputs, invocation, failures, and
   data/persistence requirements.
2. Update the applicable document in `docs/contracts/` together with the owner.
3. Implement a clearly labeled mock against that agreed contract if needed.
   Mocks return explicit placeholders, never invented analytical calculations.
4. Build CENG-1 services/API and UI against that contract and provider interface.
5. Add a real adapter and validate the contract; switch providers at the
   composition boundary without changing routes or presentation.

Integration files reserve adapter locations only. Callable domain providers and
mock payloads are deferred because their input/output contracts are **TBD**.
Do not treat a placeholder file as a completed contract or integration.

For CENG-2, first migrate the owner's existing code into
`modules/scenario-engine/`, preserving its internal organization where possible.
Validate its public contract, then implement the CENG-1 adapter. See the
[migration guide](../../modules/scenario-engine/README.md). Its distribution name
and import path remain owner decisions; the directory's hyphen is not a Python
import path. CENG-1 must not import that path directly or rewrite the engine.

## Data workflow

```text
Dataset selected -> profiling -> agreed common data schema -> database schema
-> reproducible data pipeline -> PostgreSQL
```

The future pipeline is source data -> validation -> cleaning -> transformation /
aggregation -> processed data -> PostgreSQL. Preserve originals in `data/raw/`;
write generated outputs to `data/processed/`. Dataset selection precedes
dataset-specific transformations. Separate observed, assumed, simulated, and mock
data explicitly; provenance format is **TBD**.

## Frontend and Stitch

React Router owns route definitions, `AppShell` owns navigation/layout, page
components own replaceable presentation, and `src/api/` owns HTTP access. The
current pages are structural placeholders. Later: Google Stitch designs -> page
presentation -> existing shell/routing -> approved API integration.

The development and local preview servers proxy `/api/health` to FastAPI's
`/health`. This proxy is local tooling, not a new backend endpoint. No deployment
or production proxy configuration is supplied. Scenario UI ownership and its
integration into the dashboard require agreement with CENG-2.

## Open decisions

See [the decision register](../decisions/open-decisions.md) and the
[architectural principles](principles.md). Recommendations are not decisions.
