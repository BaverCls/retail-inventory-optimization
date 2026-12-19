# Final integration QA and demonstration

This review predates the final integration. Supabase publication, the IE-2 plan
and the shared AI Analyst have since been completed; see the
[current status](status.md#final-integration).

## Repository and runtime

The review started from clean `main` at `1c2f871`, matching GitHub. The current
history contains the historical forecast, IE-2 report, simulation and Scenario
Sandbox merges. Both the historical forecast and scenario routers were already
registered. No merge resolution was needed.

React and Vite call FastAPI. The canonical tables, the prototype forecast and
0/1 assortment runs, and the separate Report 4 forecast use PostgreSQL and
Alembic. The final IE-2 experiment consumes a saved forecast handoff through an
offline adapter. The Sandbox serves saved files and never runs simulation per
request. The Analyst prototype uses an independent read-only SQLite snapshot.
[Architecture](../architecture/system-overview.md) · [Read API](../api/api-design.md)

## Results and limitations

| Contribution | Reproduced evidence | Remaining decision |
| --- | --- | --- |
| CENG-1 data | 49 historical products, 25 final-visit products, 781 visits, 26,333 slot observations, 4,429 product-weeks, 164 weeks and 78,047 curated units | Shared Supabase migration and run publication require authorization. |
| IE-1 and CENG-1 forecasting | Two horizons with 325 observations each, 2,600 model outcomes, 304 saved metric groups, and 25 products with 13 dated planning values each. Planning total 3,048.72 versus 2,330 recorded units, +30.85% bias. | IE-1 owns model interpretation and any bias mitigation. |
| CENG-1 historical assortment demo | Both 0/1 solvers selected 16 products, used 20 assumed slots and scored 551.051347 forecast sales units. | The provisional workflow is labeled separately from IE-2. |
| IE-2 placement and replenishment | The forecast-linked experimental replay preserved the submitted 32-slot allocation and policy CSV byte for byte. At the observed visit frequency, DP and Greedy both scored 1,883.18 in expected gross profit with the refreshed forecasts. In the reconstructed-demand replay, two weekly visits gave 26 visits, 100% estimated fill and 14.6% higher net contribution under the assumed visit cost of 10. | IE-2 must confirm economic inputs, ABC targets, the online policy output and persistence. The fitted operator baseline can have `s > S` because it estimates the two values independently. Preserve these historical estimates until IE-2 decides how to interpret them. |
| CENG-2 scenario replay | January–June calibration produced `p=0.80` and `weekend_sd=0.35`. Seven frozen July–August weeks, the independent test, gave 17.32% MAPE and +14.79% bias. The September–February hold-out with the January–August fit gives 139.86% MAPE: observed sales fell to 35–66% of the simulated level, while the real visit calendar is already in the replay. One retrospective multiplier (×0.51) leaves 43.4%. | Given actual visits and historical replenishment in replay, these are conditional simulation comparisons. The 139.86% measures a demand shift the stationary model does not predict; see the [scenario engine limitations](../../modules/scenario-engine/README.md#validation-and-limitations). The retrospective level adjustment uses hold-out observations. |
| CENG-2 Sandbox | 55 simulated scenarios, each with 1,000 replications. On the same 625-unit IE-2 physical shelf, the two Group E policies yield about 99.79% fill and 221.09 product refills for fill-to-par, versus 98.89% and 76.45 for the paired `(s,S)` policy. | Scenario continuation and its assumptions remain subject to team confirmation. The Group E schedule, demand and accounting differ from the IE-2 historical replay. |
| Analyst prototype | The local SQLite pipeline answered all 19 reference SQL queries and handled three refusals under a mock provider. The executor enforces its table scope, read-only access, row limit and timeout. | CENG-2 and CENG-1 must agree on reporting views, PostgreSQL privileges, provider and production response contract. The mock exercises transport and execution with the gold SQL. Live Gemini and numerical grounding of generated prose still need verification. |

The workbook currency is unspecified. Cost figures in the IE-2 experiment are
historical assumptions from its submitted analysis. Preserve original reports
and result workbooks when comparing the new run.

The summer replay previously reused the walk-away probability fitted through
August. The corrected summer run fits both simulation parameters and demand
before July. The later hold-out uses the documented January–August refit.
The Sandbox previously combined an IE-2 reorder threshold of 11 with a recorded
target of 9 for product 565. Both Group E policies now use the IE-2 physical
target of 16 for that product. The generator validates the pairing, and its
output bundle records the input fingerprints.

## Windows reproduction

Run from the repository root with Python 3.11+, Node supported by
`frontend/package.json`, and a dedicated local PostgreSQL database created for
this demonstration. In PowerShell, set `DATABASE_URL` to that local database.

```powershell
py -3.11 -m venv .venv
$py = Join-Path $PWD '.venv\Scripts\python.exe'
& $py -m pip install -e './backend[dev]'
& $py -m pip install -r modules/scenario-engine/requirements.txt
& $py -m pip install -r modules/ie2/report4/requirements.txt
$env:DATABASE_URL = 'postgresql+psycopg://<local-user>:<local-password>@127.0.0.1:5432/<demo-db>'
& $py -m alembic -c backend/alembic.ini upgrade head
& $py -m alembic -c backend/alembic.ini check
& $py -m app.services.ingestion --source data/reference/Otomat_9561_Veri_Seti.xlsx
$report4 = (& $py -m app.services.historical_forecasting) | Out-String | ConvertFrom-Json
$prototype = (& $py -m app.services.forecasting) | Out-String | ConvertFrom-Json
& $py -m app.services.optimization --input data/reference/assortment-forecast-demo.json --forecast-run $prototype.run_id
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Start the dashboard in a second PowerShell terminal.

```powershell
Set-Location frontend
npm.cmd ci
$env:API_PROXY_TARGET = 'http://127.0.0.1:8001'
npm.cmd run dev
```

Open the local dashboard at [port 5173](http://127.0.0.1:5173) and the local
[OpenAPI UI](http://127.0.0.1:8001/docs). To reproduce the IE-2 experiment,
return to the repository root in a third terminal.

```powershell
$py = Join-Path $PWD '.venv\Scripts\python.exe'
$module = Join-Path $PWD 'modules\ie2\report4'
$run = (Invoke-RestMethod 'http://127.0.0.1:8001/api/v1/forecasting/report-4/runs')[0].run_id
$handoff = Join-Path $env:TEMP ('report4-' + $run + '.json')
$replay = Join-Path $env:TEMP ('ie2-replay-' + [guid]::NewGuid())
Invoke-WebRequest "http://127.0.0.1:8001/api/v1/forecasting/report-4/runs/$run/handoff" -OutFile $handoff
& $py (Join-Path $module 'prepare_handoff.py') --handoff $handoff --output $replay
Push-Location $replay
& $py (Join-Path $module 'step2.py')
& $py (Join-Path $module 'step3.py')
& $py (Join-Path $module 'step4.py')
Pop-Location
```

Re-run the Sandbox with the generated allocation in a separate result directory.
The committed `report5` bundle is already usable. To serve alternate results, set
`SCENARIO_RESULTS_DIR` to that directory in the FastAPI terminal before startup.

```powershell
Push-Location modules/scenario-engine
$scenarioOut = Join-Path $env:TEMP ('scenario-replay-' + [guid]::NewGuid())
& $py -m simulation.report5 --ie2-allocation (Join-Path $replay 'alloc_tab.csv') --output $scenarioOut
Pop-Location
```

`python -m simulation.report4` from the scenario module regenerates all Report 4
tables and figures. The corrected summer scores are in
[`validation_metrics.csv`](../../modules/scenario-engine/outputs/report4/validation_metrics.csv).
The separate hold-out, stockout analysis and January–August calibration keep
their original inputs.

## Verification

The fresh PostgreSQL 18 migration and the populated `0004` → `0005` upgrade
passed Alembic's schema check. Loading the workbook twice and migrating a
populated database yielded matching digests for all four canonical tables.
RLS was enabled on all 18 project tables, including Alembic's version table,
with no direct client-role SELECT grants in the isolated cluster.
The read-only scenario adapter matched the workbook on counts, dates, sales,
inventory, capacity and revenue. FastAPI served both merged routers and the
recomputed scenario bundle against the isolated setup.

Baseline backend and frontend tests passed at 64 and 28 tests respectively.
After the changes, 67 backend tests, 28 frontend tests, 29 scenario tests and
16 offline IE-2/Analyst tests passed. The isolated Analyst mock replay exercised
22 additional reference questions. TypeScript and the production build passed.
Chromium covered the seven dashboard views in English and Turkish at 1280,
820 and 390 px.

```powershell
$py = Join-Path $PWD '.venv\Scripts\python.exe'
& $py -m pytest backend/tests
Push-Location modules/scenario-engine
& $py -m pytest
Pop-Location
Push-Location modules/ie2/report4
& $py -m pytest test_prepare_handoff.py llm/test_safety.py
Pop-Location
Push-Location frontend
npm.cmd test
npm.cmd run typecheck
npm.cmd run build
Pop-Location
& $py -m pip check
git diff --check
```

## Demonstration checklist

- Reconcile the aggregate counts in Overview and inspect a product's historical stock, missing observations and weekly sales.
- Show both forecast horizons and the separate 13-week planning tab. Explain the positive planning bias and keep the prototype available for comparison.
- Show the labeled 20-slot demo. Present the separate 32-slot IE-2 comparison and its cost and service assumptions from the offline replay.
- In Scenario Sandbox, select Group E and compare the two policies using the same physical shelf. State that its fill rates are simulated.
- Show the pending Replenishment and AI Analyst states, and demonstrate the separate SQLite mock pipeline if useful for the defense.
- Check navigation and retry behavior in English and Turkish. Seed the demo database and run the API checks before presenting.
