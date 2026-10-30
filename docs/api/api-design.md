# API design

Owner: CENG-1 supporting API/software. CENG-2 leads final system integration and
testing under finalized Progress Report No. 1. Status: backend skeleton only.

## Current application endpoint

```http
GET /health
```

Returns HTTP 200 with `{"status":"ok"}`. It reports process liveness only; it
does not probe PostgreSQL, datasets, or external modules. No input is required.

FastAPI also supplies its standard `/docs`, `/redoc`, and `/openapi.json`
documentation routes; these are framework tooling, not domain endpoints.

## Core CENG-1 API

Future areas may include products, sales, inventory, forecasts, optimization,
and planning results for the supporting results interface.
Endpoint paths, payloads, filters, errors, and persistence are **TBD**. None are
implemented. Do not invent domain fields to make endpoints appear complete.

Routes handle HTTP; schemas define confirmed inputs/outputs; services own CENG-1
application behavior. Keep business logic and SQL out of routes.

## Integration endpoints/adapters

Forecast, assortment, replenishment, LLM analyst, and scenario engine interfaces
are **TBD** in the [IE-1](../contracts/ie1-contract.md),
[IE-2](../contracts/ie2-contract.md), and
[CENG-2](../contracts/ceng2-contract.md) contracts.

IE-1 defines/evaluates forecasting methodology; IE-2 formulates assortment and
owns replenishment planning/operational analysis; CENG-1 implements the agreed
forecasting/optimization methods and supporting data connections; CENG-2 owns
the read-only LLM/Text-to-SQL component and final integration/testing. Scenario
interfaces are preserved optional/secondary work, not core API requirements.
Only owner descriptions and pending section placement have been realigned;
no business request/response schemas are finalized in this task.

Prefer a Python adapter in the same runtime when suitable. REST/JSON is an
option when a service boundary has a concrete purpose, not a requirement for
every module. Do not implement speculative analytical endpoints now.

Document agreed public contracts alongside their implementation and validate
both mock and real providers against the same contract. Clearly identify mock
outputs; never add arbitrary forecasting, optimization, or simulation formulas.

## Local frontend access

The retained frontend health client can request `/api/health`; Vite's local
dev/preview proxy forwards it to `http://127.0.0.1:8000/health`. That client and
the `BackendHealth` component are not mounted by the current six-screen demo,
which uses standalone mock data. The backend path remains `/health`.

Business APIs follow stable prepared data and model outputs in the
[roadmap](../planning/ceng1-roadmap.md). Production deployment is outside the
academic prototype's current priority; no deployment or broad CORS is configured.
