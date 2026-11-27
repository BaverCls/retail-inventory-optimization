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
| **No. 4** (30 Nov – 4 Dec 2026) | Methodology and Tools, Progress and Results | Week 1 (28 Nov – 3 Dec): replay the historical visit calendar inside the window and compare simulated vs real weekly sales (MAPE); hold-out check on Sep 2008 – Feb 2009 (sales roughly halved, fewer visits); sensitivity analysis for the walk-away probability `p`; refine weekend variability if validation requires it. | Validation plots and MAPE, `p` sensitivity table |
| **No. 5** (14 – 16 Dec 2026) | Methodology and Tools, Progress and Results | Weeks 2–3 (5 – 13 Dec): database adapter (read the project PostgreSQL tables, access via CENG-1); what-if scenarios: restock frequency, Friday-night visit, slot/par allocation, demand ±10% / ±20% and the observed drop; assortment scenarios with IE-2's Knapsack selection and comparison with `(s,S)`; JSON/CSV results for the LLM analyst. | Adapter with tests, scenario comparison tables and charts, JSON/CSV result files |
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

## Code layout and usage

```text
simulation/data.py     workbook adapter -> canonical tables, service intervals, slot plan
simulation/demand.py   censored NB / Poisson fits, weekend factor
simulation/engine.py   Scenario settings, run_scenario() -> ScenarioResult (JSON/CSV)
simulation/report3.py  tables, figures and baseline runs for Report No. 3
tests/                 pytest suite
```

From the repository root, once: `python -m venv .venv` and
`.\.venv\Scripts\python.exe -m pip install -r modules/scenario-engine/requirements.txt`.
Then from `modules/scenario-engine/`:

```powershell
..\..\.venv\Scripts\python.exe -m pytest
..\..\.venv\Scripts\python.exe -m simulation.report3
```

Report No. 3 outputs are written to `outputs/report3/` (`summary.md` lists the key numbers).
