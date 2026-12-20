# CENG-1 frontend

The React and Vite interface uses one stylesheet (`src/styles.css`) and small SVG
charts of its own (`src/components/charts/`). Its workspace adapter loads typed
responses from FastAPI, which reads the project's PostgreSQL database.
[Design references](../docs/design/mockups/) · [API reference](../docs/api/api-design.md)

## Run on Windows

With the existing virtual environment and configured root `.env`, start FastAPI
from the repository root in PowerShell.

```powershell
$env:UVICORN_PORT = "8001"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1
```

In a second PowerShell terminal, from the repository root:

```powershell
cd frontend
npm.cmd ci
$env:API_PROXY_TARGET = "http://127.0.0.1:8001"
npm.cmd run dev
```

Open <http://127.0.0.1:5173>. Visit <http://127.0.0.1:5173/api/v1/overview>
to check the full request path. The direct FastAPI documentation is at
<http://127.0.0.1:8001/docs> with the example port. For a new database or virtual environment, follow
the [backend setup guide](../backend/README.md).

Vite development and preview forward `/api/v1` to `http://127.0.0.1:8000` by
default. Set `API_PROXY_TARGET` to the backend's actual address. For a
persistent local override, copy `.env.example` to the ignored `.env.local` in
`frontend/` and set the target there. The shell value takes precedence.
Restart Vite after changing its local environment file. If port 5173 is
occupied, use `npm.cmd run dev -- --port 5174` and open the corresponding URL.
The optional `VITE_API_BASE_URL` in
[the frontend environment example](.env.example) is a public origin or
path prefix before `/api/v1`. Leave it empty for the default same-origin
proxy. Cross-origin use requires the destination to allow the frontend
origin. Database credentials belong only in the backend environment.

## Manual review

1. **Overview** shows sales totals, a weekly chart (units, revenue or empty
   slots; whole period, 52 or 13 weeks) with a table view, the machine slot by
   slot at the last visit, and the ten products with the highest gross profit.
   Revenue and profit have no currency symbol because the source currency is
   unspecified.
2. **Products** lists the whole catalog in one scrolling, sortable table with
   name/manufacturer/ID, category and final-visit filters. Choose a product to
   see its weekly sales, empty-slot records, last recorded stock and plan. Gaps
   in a line are weeks without an observation.
3. **Planning → Demand forecast** compares the Report 4 models with actual sales,
   with error measures by scope and the 13-week forecast used in the plan. The
   earlier prototype opens from the same tab. MAPE is already in percent and
   MASE is a ratio. Unavailable metrics and failed models are shown explicitly.
4. **Planning → Assortment** shows the published 32-slot IE-2 plan with DP,
   Greedy and observed slots for each visit frequency. The earlier 20-slot
   trial opens separately and keeps its provisional status, provenance and
   `run` query parameter.
5. **Planning → Replenishment** compares visit plans with the operator's routine
   and lists `s` and `S` for every product, with the assumptions.
6. **Planning → Scenarios** shows saved simulation results with their confidence
   intervals and walk-away range. It is optional work.
7. **Analyst** answers a typed or ready question with an explanation, and a chart
   or table of the returned rows. It says when no verified explanation is
   available or when the Gemini key is missing.

Loading and empty results are shown in place. Failed requests
show an error and retry control. Archived fixtures under `src/data/mock/`
remain available for design reference and fixture tests. Production screens
use API data.

## Language and CSV

Use the TR / EN switch in the header. English is the default. A valid
preference persists per browser origin in `localStorage` under `rioa.language`.
Update both members of the message pair in `src/i18n/messages.ts` when adding
interface text. The locale provider formats dates, numbers, and availability
labels for `en-US` or `tr-TR`. Product names, manufacturers, identifiers,
authored input descriptions, and declared custom units stay in their source
form. Known categories have translated labels. Built-in demonstration descriptions and documented status
codes have translated display labels.

CSV exports all rows matching the active catalog filters, with units sold,
revenue and gross profit. The `products.csv` file uses a UTF-8 BOM, English column headings, unlocalized
IDs, `Yes`/`No` for final-visit presence, and empty fields for missing data.
Quotation marks, commas, and line breaks are escaped. Formula-like text is
prefixed with an apostrophe for spreadsheet import.

## Checks

Run from `frontend/`.

```powershell
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

The frontend tests mock HTTP responses. Live validation uses the running
Vite and FastAPI services with the configured Supabase database.
