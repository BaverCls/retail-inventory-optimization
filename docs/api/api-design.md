# API design

Owner: CENG-1. Status: Initial skeleton.

## Current application endpoint

```http
GET /health
```

Returns HTTP 200 with `{"status":"ok"}`. It reports process liveness only; it
does not probe PostgreSQL, datasets, or external modules. No input is required.

FastAPI also supplies its standard `/docs`, `/redoc`, and `/openapi.json`
documentation routes; these are framework tooling, not domain endpoints.

## Core CENG-1 API

Future areas may include products, sales, inventory, and dashboard/reporting.
Endpoint paths, payloads, filters, errors, and persistence are **TBD**. None are
implemented. Do not invent domain fields to make endpoints appear complete.

Routes handle HTTP; schemas define confirmed inputs/outputs; services own CENG-1
application behavior. Keep business logic and SQL out of routes.

## Integration endpoints/adapters

Forecast, assortment, replenishment, LLM analyst, and scenario engine interfaces
are **TBD** in the [IE-1](../contracts/ie1-contract.md),
[IE-2](../contracts/ie2-contract.md), and
[CENG-2](../contracts/ceng2-contract.md) contracts.

Prefer a Python adapter in the same runtime when suitable. REST/JSON is an
option when a service boundary has a concrete purpose, not a requirement for
every module. Do not implement speculative analytical endpoints now.

Document agreed public contracts alongside their implementation and validate
both mock and real providers against the same contract. Clearly identify mock
outputs; never add arbitrary forecasting, optimization, or simulation formulas.

## Local frontend access

The frontend client requests `/api/health`; Vite's local dev/preview proxy
forwards it to `http://127.0.0.1:8000/health`. The backend path remains `/health`.
Production hosting and cross-origin policy are future decisions; this skeleton
does not configure deployment or broad CORS access.
