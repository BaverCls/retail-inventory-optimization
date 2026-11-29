# CENG-1 frontend

The React and Vite dashboard preserves the project's shared shell, responsive
navigation, tables, and Recharts presentation. Its workspace adapter loads typed
responses from FastAPI, which reads the project's PostgreSQL database.
[Design references](../docs/design/mockups/) · [API reference](../docs/api/api-design.md)

## Run on Windows

With the existing virtual environment and configured root `.env`, start FastAPI
from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second PowerShell terminal, from the repository root:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open <http://127.0.0.1:5173>. Visit <http://127.0.0.1:5173/api/v1/overview>
to check the full request path. The direct FastAPI documentation is at
<http://127.0.0.1:8000/docs>. For a new database or virtual environment, follow
the [backend setup guide](../backend/README.md).

Vite development and preview forward `/api/v1` to `http://127.0.0.1:8000`.
Set the server-side `API_PROXY_TARGET` in the Vite process environment if
FastAPI uses a different address. The optional `VITE_API_BASE_URL` in
[the frontend environment example](.env.example) is a public origin or
path prefix before `/api/v1`. Leave it empty for the default same-origin
proxy. Cross-origin use requires the destination to allow the frontend
origin. Database credentials belong only in the backend environment.

## Manual review

1. **Overview** shows canonical sales totals, the reporting period, weekly
   recorded sales, and catalog counts at the final visit and across history.
   Revenue and profit are displayed without a currency symbol because the
   source currency is unspecified.
2. **Products & Data** loads the paginated API catalog and provides client-side
   name/ID, category, and final-visit filters. Choose a product to see its
   dated stock snapshot and weekly recorded sales. CSV export uses the filtered
   catalog. Product gaps in the chart represent weeks without an observation.
3. **Planning → Demand Forecast** shows saved forecasts by product. The run's
   historical anchor date and weekly horizon label the forecast period. The
   chart separates observed holdout sales, holdout estimates, and future
   predictions. MAPE is already in percent and MASE is a ratio. Unavailable
   metrics, failed model outcomes, and incomplete future forecasts are shown
   explicitly.
4. **Planning → Assortment Optimization** opens the latest saved run by default.
   Select another recent run or use its `run` query parameter to review it.
   Check both algorithms' selections, capacity, and objective gap. The
   provisional badge and provenance describe the assumed budget and forecast
   sales contribution. The view reads saved results.
5. **Replenishment**, **Scenario Sandbox**, and **AI Analyst** show awaiting
   integration states. IE-2 owns the replenishment policy. Scenario work is
   optional. CENG-2 owns the analyst integration.

Loading and empty results are shown in the existing cards. Failed requests
show an error and retry control. Archived fixtures under `src/data/mock/`
remain available for design reference and fixture tests. Production screens
use API data.

## Checks

Run from `frontend/`.

```powershell
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

The frontend tests mock HTTP responses. Live validation uses the running
Vite and FastAPI services with the configured Supabase database.
