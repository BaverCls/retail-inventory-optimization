# Simulation / What-if engine — roadmap by progress report

Owner: CEN-2 (per Progress Report No. 2). Ownership in the repository-wide
documents (`AGENTS.md`, `docs/contracts/ceng2-contract.md`) still lists the
scenario engine as optional; this needs team confirmation.

Reports No. 1 and No. 2 covered the literature review, the data source decision
(Conlon & Mortimer 2021, machine `pos_id = 9561`) and the simulation method
design. The remaining work is split as follows.

| Report | Required sections | Simulation work | Deliverables |
| --- | --- | --- | --- |
| **No. 3** | Plan, Methodology and Tools, Progress and Results | Updated plan (this table). Data preparation: calibration window, service events, weekday/weekend days, stock-out censoring. Demand model: censored Negative Binomial MLE per product, Poisson vs NB comparison, weekend factor, market shares. Engine v1: daily Monte Carlo, slot capacities, fill-to-par restocking, share-based substitution, KPIs with 95% CI, common random numbers. First baseline run. | Demand parameter table, naive vs censoring-corrected demand chart, distribution-fit chart, baseline KPI tables (30 / 90 days), stock trajectory chart |
| **No. 4** (30 Nov – 4 Dec 2026) | Methodology and Tools, Progress and Results | Done (6 Dec): historical replay of the real visit calendar with the stock operators actually left; weekly MAPE in-sample, temporal out-of-sample (fit Jan–Jun, test Jul–Aug 2008) and hold-out Sep 2008 – Feb 2009; `p` calibrated by simulated moments; weekend variability refined with a common weekend demand level (`weekend_sd`, 7 Dec); stock-out frequency check; `p` sensitivity of the baseline KPIs. | `outputs/report4/` (summary, 4 figures, CSV tables) |
| **No. 5** (14 – 16 Dec 2026) | Methodology and Tools, Progress and Results | Done (13 Dec): read-only database adapter (`database.py`, tested on an SQLite copy of the CENG-1 schema; not yet run against the project database); engine options for IE-2's `(s,S)` rule and delisted products; 55 what-if runs (`report5.py`): visit schedule 6/5/3/2/1 per week, IE-2's DP slot allocation, demand ±10% / ±20%, the observed drop (×0.66, ×0.51, ×0.35), fill-to-par vs `(s,S)`, all key runs also at the ends of the `p` range; JSON/CSV result files for the LLM analyst. | `outputs/report5/` (summary, 2 figures, tables, `scenario_*` result files) |
| **Final report & presentation** (18 – 31 Dec 2026) | Full report, slides | Consolidate results, limitations (data gaps, assumptions), conclusions, individual report, demo. | Simulation chapter, slides, demo run |

## Data facts behind the plan (from profiling the workbook)

- Visits are at night (mostly 22:00–07:00), Monday–Friday. A visit restocks the
  machine for that business day, so sales between visits are counted in whole
  demand days.
- `par_level == capacity` in 97% of slot records: the historical policy is
  fill-to-par at each visit.
- 17 products left the machine on 2007-12-20; the assortment is stable after
  that. From September 2008 machine sales fall from about 60 to under 30 units
  per day and visits drop to about 3 per week. Calibration therefore uses
  **2008-01-01 → 2008-09-01**; the later months are kept for a hold-out check.
- Machine at the end of the window: 32 slots, 25 products, 413 units capacity.
- Weekend days have well under half of weekday demand, and weekend intervals
  vary much more than weekday ones.
- Not in the data (documented assumptions): walk-away probability on stock-out,
  holding cost, visit cost, currency, stock between visits.

## Validation findings that shape Report No. 5 (from `outputs/report4/summary.md`)

- Calibrated values are in `outputs/report4/calibrated_parameters.json`; scenario
  runs should read them from there.
- Walk-away probability: the data supports `p` in about [0.37, 0.79]; the combined
  estimate is 0.70. Report 3 used the assumed 0.5. Use 0.70 for scenarios and report
  lost-sales results over the range, because they double across it.
- Weekend variability: with independent days, weekend intervals varied 1.8 times
  less than observed. A common weekend demand level (Gamma, mean 1,
  `weekend_sd` = 0.41) now matches the observed spread; weeks inside the simulated
  90% range rose from 44% to 66%. `DemandModel.weekend_sd` defaults to 0, so Report 3
  outputs are unchanged.
- Machine sales level is reproduced in-sample (bias 0.7%, weekly MAPE 10.8%). One-weekday
  intervals still vary about 1.3 times more than simulated (weekday co-movement).
- The model has no holidays and no seasonality: holiday weeks and the summer weeks
  are the largest errors. The Sep 2008 – Feb 2009 drop is gradual (observed /
  simulated falls from 0.66 to 0.35), so a single demand multiplier does not
  describe it.
- The busiest products sell out more often in the simulation than in the data, and
  real sales rise with the stock on the shelf. Possible refinements (team decision):
  holiday calendar, a common weekday demand level, stock-dependent demand.

## Code layout and usage

```text
simulation/data.py     workbook adapter -> canonical tables, service intervals, slot plan
simulation/demand.py   censored NB / Poisson fits, weekend factor
simulation/engine.py   Scenario settings, run_scenario() -> ScenarioResult (JSON/CSV)
simulation/report3.py  tables, figures and baseline runs for Report No. 3
simulation/replay.py   historical replay on the real visit calendar and shelf states
simulation/report4.py  p calibration, validation and sensitivity for Report No. 4
simulation/database.py read-only adapter for the project PostgreSQL tables (DATABASE_URL)
simulation/scenarios.py what-if building blocks and the JSON/CSV export for the LLM analyst
simulation/report5.py  what-if scenarios for Report No. 5
inputs/ie2/            IE-2 slot allocation and (s,S) inputs (copied, see its README)
tests/                 pytest suite
```

From the repository root, once: `python -m venv .venv` and
`.\.venv\Scripts\python.exe -m pip install -r modules/scenario-engine/requirements.txt`.
Then from `modules/scenario-engine/`:

```powershell
..\..\.venv\Scripts\python.exe -m pytest
..\..\.venv\Scripts\python.exe -m simulation.report3
..\..\.venv\Scripts\python.exe -m simulation.report4   # about 15 minutes
..\..\.venv\Scripts\python.exe -m simulation.report5   # about 5 minutes
..\..\.venv\Scripts\python.exe -m simulation.database  # compare the database with the workbook (needs DATABASE_URL)
```

Report outputs are written to `outputs/report3/`, `outputs/report4/` and `outputs/report5/` (`summary.md` lists the key numbers).
