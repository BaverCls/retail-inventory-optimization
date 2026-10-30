# CENG-1 frontend

React + Vite + TypeScript dashboard using the six final design references in
[`docs/design/mockups/`](../docs/design/mockups/). The screens use real React
components, charts, and tables; reference screenshots are not application assets.

Under finalized Progress Report No. 1, this frontend is supporting infrastructure
for results display and academic demonstration. Preserve useful screens and
components while prioritizing data and analytical implementation. Scenario
Analysis is optional/secondary/experimental, subject to team reconfirmation;
it is not a mandatory core deliverable. No new pages or visual expansion are
required by the [current roadmap](../docs/planning/ceng1-roadmap.md).

## Run and validate

Use Node 20.19+ on the 20.x line, or Node 22.12+, with npm. From `frontend/`
in PowerShell:

```powershell
npm.cmd ci
npm.cmd run dev
```

Open <http://127.0.0.1:5173>. The UI does not require FastAPI, PostgreSQL,
credentials, or an `.env` file. Use `npm` instead of `npm.cmd` outside Windows.
`npm.cmd` avoids PowerShell's `npm.ps1` execution-policy restriction.

```powershell
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
npm.cmd run preview
```

`build` includes TypeScript validation. Preview serves the production bundle at
<http://127.0.0.1:4173> for local verification. There is no deployment step and
ten focused catalog, chart-inspection, and mock-selection tests use Node's built-in test runner (Node 22.12+
required for the TypeScript stripping flag used by `npm.cmd test`).

## Screens and interactions

| Route         | Screen                     | Local interactions                                                                                                                         |
| ------------- | -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `/`           | Overview                   | Reporting periods, sales/forecast point inspection, series selection, exports, inventory-status drill-down                                 |
| `/products`   | Products & Inventory       | URL-backed search/category/status filters and sorting, pagination, daily demand inspection, contextual planning/forecast links, CSV export |
| `/forecast`   | Demand Forecast            | URL-backed product/category/horizon selection, all-dates or forecast-only view, exact forecasts/ranges, explicit view reset                |
| `/planning`   | Assortment & Replenishment | Capacity segment inspection and category filtering, candidate search/reset, selected-product policy view, recommendation CSV export        |
| `/scenarios`  | Scenario Analysis          | Saved configuration presets, comparison series/metric inspection, reset, experiment loading                                                |
| `/ai-analyst` | AI Analyst                 | Suggested questions, saved analyses, per-product chart inspection, contextual product links, reporting details and CSV export              |

The desktop sidebar highlights the active route. Smaller screens use a navigation
drawer, stacked sections, and horizontally scrollable tables. Unknown routes
show the existing not-found page.

## Inspecting chart values

Click or tap a chart point/bar to select it. Its exact values remain visible
below the chart after the pointer leaves, with a matching selection marker in
the chart. Choose a date, product, or metric from the selector, or use the
previous/next controls; native controls also support keyboard and mobile use.
Missing values are shown as `—`, separately from genuine zero values.

Series buttons show or hide individual series for a focused comparison. At
least one series remains visible. **View values** opens the exact-values table;
selecting a row changes the inspected point. **Export values** downloads the
current visible series and rows as CSV. The Forecast screen's **Forecast only**
control expands the forecast dates without the historical period, making short
forecast windows easier to inspect. **Reset View** restores that screen's initial
date range, series, and seven-day horizon while keeping the selected product.

Products uses query parameters `q`, `category`, `status`, `sort`, `direction`, and
`product`; its filters survive refresh and browser navigation. Product links
carry the selected product into Forecast and Planning. If that product has no
saved forecast or policy fixture, the target screen explains the missing data
and offers an available selection instead of silently displaying another product.
The global **Refresh Data** control keeps current inputs and selections and
reports that the static demo snapshot is unchanged.

The scenario action loads a predefined result only when the selected parameters
match a saved fixture; it does not simulate custom parameters. AI Analyst selects
from four saved responses; unsupported questions show a message. No LLM is called,
no SQL is generated, and no inventory action or purchase order is executed.

## Mock data and future integration

All current business values are **mock/demo data**. They do **not** define final
API contracts, the database schema, the final project dataset, or domain rules.
The 26-product catalog, dated reporting snapshots, forecasts, assortment decisions,
replenishment quantities, scenario results, and analyst responses are presentation
fixtures. Rendering totals, filters, and chart coordinates does not run analytical
models. Reporting dates remain tied to the supplied design references rather than
being presented as today's live data.

```text
src/App.tsx                    Existing React Router route definitions
src/components/AppShell.tsx     Shared sidebar, header, and mobile navigation
src/components/common/         Page/section headers, KPI cards, badges, product labels
src/components/charts/         Shared responsive charts, exact-value inspector, tables and series controls
src/pages/                     Replaceable screen presentation and local UI state
src/data/mock/                 Separate fixtures for each screen and shared products
src/types/                     Frontend view models, not backend contracts
src/utils/                     Display filtering/sorting, point selection, formatting and CSV export
src/api/                       Existing HTTP client boundary
```

Pages currently import typed fixtures directly from `src/data/mock/`. After the
owners confirm contracts, introduce small service/API loaders outside presentation
components and adapt approved responses into the existing view models. Replace
the fixture imports at that boundary and add the required loading/error handling;
the visual components can continue receiving the same presentation values. There
are no speculative endpoint URLs or permanent domain service interfaces.

The original health client and `BackendHealth` component remain available but are
not mounted by the prototype. The existing Vite `/api/health` to FastAPI `/health`
development/preview proxy is unchanged. Backend liveness must not imply analytical
module readiness when real integration is added.

## Dependencies and ownership

- `recharts` supplies responsive line, area, and bar charts.
- `lucide-react` supplies consistent, individually imported interface icons.
- React, React Router, Vite, and TypeScript remain the existing application stack.

CENG-1 maintains this supporting frontend and implements preprocessing, agreed
forecasting/optimization methods, and database management. IE-1 leads forecasting
methodology/evaluation; IE-2 leads assortment formulation, replenishment planning,
and operational analysis. CENG-2 owns LLM/Text-to-SQL, final system integration,
and testing. The scenario screen is preserved optional prototype UI, not an engine
implementation or CENG-2's definitive main responsibility.

The leading dataset is Conlon & Mortimer, targeting `pos_id == 9561` and roughly
20–30 products; its dictionary and exact subset require profiling. Relevant
integration details remain **TBD**: confirmed inputs/outputs and invocation;
metric definitions and units;
data provenance and freshness; failure/loading behavior; and scenario/analyst
result persistence. [`docs/contracts/`](../docs/contracts/) remains the integration
source of truth. No pending contract or domain decision is resolved by these
frontend view models.
