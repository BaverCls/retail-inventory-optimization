# CENG-2 Integration Contract

Status: Pending — interface details require owner/consumer confirmation.

Aligned to finalized Progress Report No. 1. CENG-2 owns the LLM-assisted analytical
component, Text-to-SQL implementation, system integration, and testing. CENG-1
provides prepared data, agreed analytical implementations, database management,
and supporting software connections. CENG-2's core implementation location is
coordinated with the team; this document does not mandate a new directory/service.

## LLM analyst

The analyst is read-only, explanatory, and non-autonomous. It may query approved
structured sales, forecast, optimization, and planning results and summarize or
explain them. It must not calculate forecasts, solve optimization models, or
autonomously change inventory decisions.

| Item | Agreement |
| --- | --- |
| Input | TBD |
| Output | TBD |
| Invocation method | TBD |
| Data access method | TBD |
| Required database tables/views | TBD |
| Structured output format | TBD |
| LLM provider | TBD |

## Text-to-SQL

Text-to-SQL is included in the finalized methodological scope, not an undecided
feature. Its implementation and final interface remain pending.

| Item | Agreement |
| --- | --- |
| Allowed database access | Read-only requirement; exact mechanism/scope TBD |
| Reporting views | TBD |

No database access is granted and no query-control mechanism is implemented by
this document. Agree permitted data/views, query validation, failure behavior,
and result handling with CENG-1 before connecting the analyst.

## System integration and testing

CENG-2 leads final integration/testing with component support from CENG-1 and
methodology/evaluation contributions from IE-1 and IE-2. Public interfaces,
shared data structures, and acceptance criteria must be coordinated before
changes. Preserve working frontend/backend/tests and use documented contracts
and adapters rather than rewriting other students' contributions.

## Optional / secondary scenario work

The following sections preserve prior planning. They are **not core commitments**
of the finalized report and do not define CENG-2's primary assignment. Their
continuation, ownership, scope, and integration require team reconfirmation.
The existing `/scenarios` page remains a saved-fixture prototype, not a simulator.
Existing local scenario code may be migrated to `modules/scenario-engine/` with
minimal changes if retained; see [migration guidance](../../modules/scenario-engine/MIGRATION.md).

### Scenario engine

| Item | Agreement |
| --- | --- |
| Input | TBD |
| Output | TBD |
| Invocation method | TBD |
| Data source | TBD |

### Historical replay rules

| Item | Agreement |
| --- | --- |
| Time step | TBD |
| Initial inventory | TBD |
| Lead time behavior | TBD |
| Stockout behavior | TBD |
| Replenishment behavior | TBD |

### Scenario metrics

| Item | Agreement |
| --- | --- |
| Service level | TBD |
| Lost sales | TBD |
| Dead stock | TBD |
| Average inventory | TBD |
| Profit/cost metrics | TBD |

### Experiment registry and parameter sweep

| Item | Agreement |
| --- | --- |
| Registry persistence | TBD |
| Required fields | TBD |
| Sweep parameters | TBD |
| Execution strategy | TBD |
| Main dashboard integration | TBD |

These names prescribe no formulas, schemas, or execution rules. If retained,
coordinate operational definitions with IE-2 and avoid duplicating simulation
logic or coupling internals directly to routes/database models.

## Core open decisions

- Final analyst input/output, invocation, error behavior, provider, and packaging.
- Permitted data/views, read-only access/query controls, and result persistence.
- Component handoffs and system-level evaluation/test acceptance criteria.

Optional scenario questions do not block the core data/forecasting/optimization,
replenishment, and LLM integration roadmap.
