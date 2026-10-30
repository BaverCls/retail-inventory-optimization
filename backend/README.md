# CENG-1 backend

Python 3.11+ / FastAPI. Run the following from the repository root (PowerShell).
The full path is useful on this workstation because its `python` command points
to an unusable Windows app alias. On another machine, use a working Python 3.11+
executable for the first command.

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "./backend[dev]"
.\.venv\Scripts\python.exe -m pytest backend/tests
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

No virtual environment activation or PowerShell execution-policy changes are
needed. On POSIX systems, create `.venv` with `python3 -m venv .venv`, then use
`.venv/bin/python` in place of `.\.venv\Scripts\python.exe`.

`GET http://127.0.0.1:8000/health` returns HTTP 200 and `{"status":"ok"}`.
API documentation is at `/docs`. Health means process liveness only.

| Package | Responsibility |
| --- | --- |
| `api/` | HTTP routing |
| `schemas/` | Confirmed request/response shapes |
| `services/` | Future CENG-1 application behavior and ingestion |
| `db/`, `models/` | Future common PostgreSQL persistence |
| `core/` | Future environment/configuration handling |
| `integrations/` | Reserved forecast, assortment, replenishment, LLM, scenario adapters |

Reserved packages have no domain behavior. PostgreSQL, an ORM, migrations,
environment loading, and external providers are deliberately not initialized.
`.env.example` documents future placeholders; the current app reads no secrets.
Do not add business endpoints, database columns, or callable mock payloads before
the relevant [contracts](../docs/contracts/) are confirmed.

Runtime dependencies and test extras live in `pyproject.toml`. Run dependencies
through the project virtual environment; module owners keep analytical
dependencies in their own modules. There is no Python lockfile yet; the declared
compatible ranges are not a fully reproducible environment lock.

Test extras use `httpx2`, supported by the current
[FastAPI TestClient dependencies](https://fastapi.tiangolo.com/#dependencies),
to avoid Starlette's deprecated `httpx` fallback.
