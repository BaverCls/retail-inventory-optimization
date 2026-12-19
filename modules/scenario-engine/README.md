# Optional scenario work

Status: Preserved optional / secondary / experimental work, subject to team
reconfirmation. This directory retains the earlier scenario-engine workspace;
it is **not CENG-2's definitive primary assignment** under finalized Progress
Report No. 1.

## What is here now

A working simulation of vending machine 9561 (Python package `simulation/`):

- `data.py` reads `data/reference/Otomat_9561_Veri_Seti.xlsx`; `demand.py` fits the
  censored Negative Binomial demand model; `engine.py` runs daily Monte Carlo
  scenarios; `replay.py` replays the real visit calendar for validation.
- `report3.py` and `report4.py` produce the Progress Report No. 3 and No. 4 outputs
  in `outputs/report3/` and `outputs/report4/` (each has a `summary.md`).
  Report 5 uses the January–August parameters in
  `outputs/report4/calibrated_parameters.json`. The July–August validation uses
  parameters frozen before July, saved in `temporal_validation_parameters.json`.
- `report5.py` exports the saved scenarios consumed by the FastAPI Scenario API
  and the Planning dashboard. The read-only PostgreSQL adapter reconciles the
  canonical database with the curated workbook. Saved bundles record their
  workbook, allocation and calibration fingerprints.

Setup, commands and the report-by-report plan: [ROADMAP.md](ROADMAP.md). Quick start
from this directory, after installing `requirements.txt` into the repository `.venv`:

```powershell
..\..\.venv\Scripts\python.exe -m pytest
..\..\.venv\Scripts\python.exe -m simulation.report4
..\..\.venv\Scripts\python.exe -m simulation.report5
```

## Validation and limitations

Weekly unit sales of the machine, from
[`validation_metrics.csv`](outputs/report4/validation_metrics.csv) and the
[Report 4 summary](outputs/report4/summary.md). Every check replays the real
visit calendar and the stock the operator actually left.

| Check | Parameters | Weeks | MAPE | Bias |
| --- | --- | ---: | ---: | ---: |
| In-sample, Jan–Aug 2008 | Jan–Aug fit | 32 | 10.8% | +0.7% |
| Independent test, Jul–Aug 2008 | Fit on Jan–Jun, frozen | 7 | 17.3% | +14.8% |
| Hold-out, Sep 2008 – Feb 2009 | Jan–Aug fit | 23 | 139.9% | +97.0% |
| Hold-out, one retrospective multiplier × 0.51 | Jan–Aug fit | 23 | 43.4% | +5.9% |

The independent test is July–August: every parameter was fitted before July.
Its +14.8% bias reflects lower summer demand, since the model has no seasonality.

The 139.9% hold-out error is not a failure of the replay mechanics. Observed
monthly sales fell to between 0.35 and 0.66 of the simulated level (0.66 in
September 2008, 0.35 in December). The replay already uses the real visits,
including the drop from about five to about three per week from November 2008,
so the gap is the fall in demand itself. The demand model is stationary: it
holds the January–August 2008 level and has no trend, seasonality or holiday
effect. A single multiplier of 0.51 removes the level bias but leaves 43.4% MAPE,
because the decline is gradual and the Nov–Dec holiday weeks are almost empty.
That multiplier is computed from the hold-out observations, so it is a diagnostic,
not a forecast.

Consequences for the scenarios:

- KPIs describe the January–August 2008 demand level. Groups C and D show how
  they change with lower demand (× 0.8–1.2 and × 0.66 / 0.51 / 0.35).
- A period like September 2008 – February 2009 would need a time-varying demand
  level, which this model does not provide.
- The walk-away probability is calibrated indirectly (p = 0.70, supported range
  0.37–0.79); Group F repeats the main comparisons at both ends of that range.

## Scope

CENG-2's core responsibilities are LLM-assisted analytics, Text-to-SQL,
system integration, and testing. Its main implementation placement is coordinated
with the team; this task does not move code or create a new runtime layout.

Existing local scenario code may still be migrated here if the team retains
scenario analysis. Preserve its internal structure, dependencies, and tests where
possible; no rewrite is required. Possible replay/simulation, sweeps, caching,
experiment management, and comparison remain optional scope rather than core
deliverables. Scenario Sandbox presents saved experimental results and does
not start simulations from the dashboard.

Follow [migration guidance](MIGRATION.md). Confirm optional scope/ownership first,
then agree public interfaces and data access with the relevant contributors.
Internal structure may evolve; integrate through documented contracts/adapters
and avoid duplicate analytical logic or tight coupling to routes/database models.

See the [CENG-2 contract](../../docs/contracts/ceng2-contract.md),
[system overview](../../docs/architecture/system-overview.md), and
[core roadmap](../../docs/planning/ceng1-roadmap.md). Optional scenario decisions
must not block the core data, forecasting, optimization, replenishment, and
LLM/system integration work.
