# CENG-1 frontend

React, Vite, and TypeScript dashboard for a shelf-constrained retail point. The
[four design references](../docs/design/mockups/) guide the shared shell and
desktop layout. The dashboard renders React components, tables, and Recharts
charts.

## Run and validate

From `frontend/` in PowerShell with Node 22.12 or newer:

```powershell
npm.cmd ci
npm.cmd run dev
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

Open <http://127.0.0.1:5173>. The demo runs with local fixtures. Use `npm` in
place of `npm.cmd` outside Windows.

## Screens

| Route | Screen | Interactions |
| --- | --- | --- |
| `/` | Overview | Weekly sales, top products, inventory availability, and a shortcut to replenishment |
| `/products` | Products & Data | Search, category and status filters, paging, product selection, and CSV export |
| `/planning` | Planning | Demand Forecast, Assortment Optimization, (s,S) Replenishment, and the optional Scenario Sandbox |
| `/analyst` | AI Analyst | Four supported questions with read-only analyses, product links, and CSV export |

A mobile drawer replaces the desktop sidebar. Tables and Planning tabs scroll
horizontally when needed. Product selection and Planning views use URL query
parameters. The old forecast and scenario URLs redirect to their Planning views.
The old AI Analyst URL redirects to `/analyst`.

## Mock data and future integration

`src/data/workspace.ts` exposes frontend view data to the shell and screens.
`src/data/mock/` contains the 26-product catalog, saved analytical outputs, and
supported analyst questions. `src/types/` describes presentation view models.
Catalog totals, report rows, and chart series reuse the same mock inputs.
Forecast controls switch among saved product and horizon views. The Scenario
Sandbox looks up matching preset results, and AI Analyst matches supported
questions to deterministic mock summaries and tables.

When approved backend data becomes available, adapt it in the data-access layer.
The [integration contracts](../docs/contracts/) govern that work. The Vite health
proxy remains available for backend development.
