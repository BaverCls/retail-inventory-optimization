# Implementation status

Documentation aligned on 2026-10-30 to the finalized Progress Report No. 1 as
summarized in the project realignment brief. This is a repository snapshot,
not a claim that the planned analytical system is complete.

## Implemented and preserved

- Modular monorepo, documentation structure, and contract/adapter boundaries.
- FastAPI backend skeleton, `GET /health`, and its automated health test.
- React/Vite/TypeScript frontend with six mock-data screens: Overview,
  Products & Inventory, Demand Forecast, Assortment & Replenishment,
  Scenario Analysis, and AI Analyst.
- Separate mock-data layer, view models, reusable components, responsive layouts,
  charts, tables, and local inspection/filter/export interactions.
- Backend tests, frontend tests/typecheck/build commands, and established local
  setup. See the [root setup guide](../../README.md).

The frontend uses saved fixtures, not real forecasts, optimization, inventory
actions, simulations, LLM calls, or SQL generation. Its scenario action loads
predefined results only. The retained health client/component is not currently
mounted by the prototype; `/health` reports process liveness only.

The interface supports demonstration and later analytical output integration.
Scenario Analysis is optional/secondary/experimental, subject to final team
integration decisions; keeping its existing page does not make a scenario engine
a mandatory deliverable or CENG-2's primary assignment.

## Agreed direction, not yet implemented

- The leading dataset is the Conlon & Mortimer replication package, targeting
  `pos_id == 9561` and approximately 20–30 products. No dataset files are present
  in the shared raw/processed directories; reported field semantics are unverified.
- Final ingestion/preprocessing pipeline and final PostgreSQL schema/loading.
- CENG-1 Holt-Winters and Gradient Boosting software per IE-1 methodology.
- CENG-1 Greedy and Dynamic Programming Knapsack software per IE-2 formulation.
- Final `(s,S)` replenishment logic/support under IE-2 planning.
- CENG-2 LLM/Text-to-SQL integration, final system integration, and testing.
- Real business API/data integration and integrated academic evaluation.

Read-only LLM access is a confirmed requirement; the provider, query controls,
interfaces, and access setup are not implemented or finalized.

## Realignment validation

On 2026-10-30, the existing backend health test passed (1 test), dependency
consistency check passed, and frontend tests (10 tests), TypeScript validation,
and production build passed. Frontend tests emit Node's existing experimental
type-stripping warning; no test failed. These checks validate the preserved
skeleton/prototype, not the unimplemented analytical models.

Source review found only responsibility comments/docstrings changed: Python
ASTs excluding docstrings and frontend non-comment token streams are unchanged.
Pages, fixtures, components, routing, styles, tests, dependency manifests, and
technology configuration were preserved. No algorithm or API schema was added.
Documentation links resolve and `git diff --check` passed. No branch or commit
was created as part of the realignment.

## Next work

Documentation realignment completes phase 1 of the [CENG-1 roadmap](ceng1-roadmap.md).
Next, obtain/profile the identified dataset and confirm preprocessing/common data
structures with the relevant IE owners. Implementation then follows the roadmap's
methodology, formulation, and integration handoffs. Outstanding details are in
[open decisions](../decisions/open-decisions.md); confirmed roles/methods should
not be relisted as undecided.
