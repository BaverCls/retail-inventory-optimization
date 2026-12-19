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
  Calibrated parameters for scenario runs: `outputs/report4/calibrated_parameters.json`.
- It reads the workbook only; it has no database, API or frontend connection yet.

Setup, commands and the report-by-report plan: [ROADMAP.md](ROADMAP.md). Quick start
from this directory, after installing `requirements.txt` into the repository `.venv`:

```powershell
..\..\.venv\Scripts\python.exe -m pytest
..\..\.venv\Scripts\python.exe -m simulation.report4
```

## Scope

CENG-2's core responsibilities are LLM-assisted analytics, Text-to-SQL,
system integration, and testing. Its main implementation placement is coordinated
with the team; this task does not move code or create a new runtime layout.

Existing local scenario code may still be migrated here if the team retains
scenario analysis. Preserve its internal structure, dependencies, and tests where
possible; no rewrite is required. Possible replay/simulation, sweeps, caching,
experiment management, and comparison remain optional scope rather than core
deliverables. The existing frontend Scenario Analysis page is retained as a
saved-fixture prototype and does not run a simulation.

Follow [migration guidance](MIGRATION.md). Confirm optional scope/ownership first,
then agree public interfaces and data access with the relevant contributors.
Internal structure may evolve; integrate through documented contracts/adapters
and avoid duplicate analytical logic or tight coupling to routes/database models.

See the [CENG-2 contract](../../docs/contracts/ceng2-contract.md),
[system overview](../../docs/architecture/system-overview.md), and
[core roadmap](../../docs/planning/ceng1-roadmap.md). Optional scenario decisions
must not block the core data, forecasting, optimization, replenishment, and
LLM/system integration work.
