# CENG-2 Integration Contract

Status: Pending

## Scenario Engine

| Item | Agreement |
| --- | --- |
| Input | TBD |
| Output | TBD |
| Invocation method | TBD |
| Data source | TBD |

## Historical Replay Rules

| Item | Agreement |
| --- | --- |
| Time step | TBD |
| Initial inventory | TBD |
| Lead time behavior | TBD |
| Stockout behavior | TBD |
| Replenishment behavior | TBD |

## Scenario Metrics

| Item | Agreement |
| --- | --- |
| Service level | TBD |
| Lost sales | TBD |
| Dead stock | TBD |
| Average inventory | TBD |
| Profit/cost metrics | TBD |

Metric definitions, calculation responsibilities, units, and persistence remain
**TBD**. Names here do not prescribe formulas.

## Experiment Registry

| Item | Agreement |
| --- | --- |
| Persistence | TBD |
| Required fields | TBD |

## Parameter Sweep

| Item | Agreement |
| --- | --- |
| Parameters | TBD |
| Execution strategy | TBD |

## Main Dashboard Integration

TBD. Planner/comparison UI ownership and whether scenario results appear in the
main dashboard require explicit agreement with CENG-2. No scenario route is
implemented in the initial frontend.

## CENG-2 Ownership

**CENG-2 owns the internal simulation logic. CENG-1 must not duplicate it.**
CENG-2 also owns replay, sweeps, experiment registry, comparison, and optional
result caching. CENG-1 owns the adapter to its agreed public interface.

Existing code may be migrated into `modules/scenario-engine/` without a rewrite.
See the [migration guide](../../modules/scenario-engine/README.md). Do not couple
the engine to FastAPI routes or CENG-1 database internals.

## Open Decisions

- Decision Required: public interface, packaging, invocation, failures, and versions?
- Decision Required: replay inputs/rules and integration with IE-1 outputs?
- Decision Required: metric definitions and their relationship to IE-2 analytics?
- Decision Required: run/result persistence, optional caching, and sweep execution?
- Decision Required: planner/comparison UI ownership and main dashboard integration?
