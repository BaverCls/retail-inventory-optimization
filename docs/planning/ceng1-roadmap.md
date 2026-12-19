# CENG-1 development roadmap

Basis: finalized Progress Report No. 1, as summarized in the realignment brief.
The phases describe priorities and dependencies. The initial historical API
was delivered with data preparation and PostgreSQL. Analytical work follows the
remaining owner handoffs.
See [implementation status](status.md) and [methodology](../methodology.md).

| Phase | Work | Deliverables / handoff |
| --- | --- | --- |
| 1. Documentation realignment | Align roles, literature, methodology, architecture descriptions, contracts, status, and roadmap | Complete; preserved working code and explicit pending decisions |
| 2. Dataset profiling and preparation | Profile the curated 9561 workbook and verify grain, keys, ranges, semantics, and quality | Completed for the curated dataset. See the [profile](../data/dataset-profile.md) and [dictionary](../data/data-dictionary.md). |
| 3. Data pipeline and database | Validate workbook structure and keys, reproduce weekly controls, migrate and load PostgreSQL | Implemented and validated on an isolated PostgreSQL instance. See [backend setup](../../backend/README.md). |
| 4. Forecast implementation | Implement the prototype and then integrate the supplied Report 4 historical methodology | Four-model rolling-origin evaluation and the fixed-origin handoff implemented and validated on isolated PostgreSQL. Prototype results remain accessible. [Forecasting](../forecasting.md) |
| 5. Assortment implementation | Implement the 0/1 Knapsack input layer, Greedy and Dynamic Programming comparison, and result storage | [Implemented and verified on Supabase with provisional inputs](../optimization.md). IE-2's objective, candidate policy, capacity and discretization approval remain pending. |
| 6. Replenishment support/integration | Prepare canonical and saved-run references for future `(s,S)` outputs | [Handoff documented](../contracts/ie2-contract.md#replenishment). IE-2 confirms rules and output shape before validation, storage or exposure. |
| 7. Backend/API layer | Expose historical data, saved forecasts and assortment comparisons | [Read APIs](../api/api-design.md) include the separate Report 4 evaluation and historical handoff. Shared consumer sign-off remains pending. |
| 8. Real frontend data integration | Connect the existing dashboard to canonical retail data and saved analytical results | Overview, Products & Data, Demand Forecast, and Assortment Optimization read FastAPI. External-module views show integration status. [Frontend guide](../../frontend/README.md) |
| 9. CENG-2 integration | Supply agreed structured data/results for LLM Analyst and Text-to-SQL; support system-level testing | CENG-2-owned LLM integration and final system integration/testing; CENG-1 supports its component handoffs |
| 10. Evaluation and finalization | End-to-end validation, comparative and agreed baseline evaluation, reproducibility, limitations, documentation, report and presentation | Integrated academic evaluation and final demonstration with all contributors |

## Coordination gates

- IE-1 owns forecasting methodology/evaluation, not all software implementation.
- IE-2 owns assortment formulation, replenishment planning, and operational
  analysis. CENG-1's supporting implementation does not transfer that ownership.
- CENG-2 owns LLM/Text-to-SQL and final integration/testing. Its interface needs
  shape data access, but the LLM must not compute forecasts or solve optimization.
- Confirm shared structures and document public contracts before changing them.
  Internal implementation/packaging locations can evolve by agreement; existing
  module directories are responsibility areas rather than rigid restrictions.
- Keep final schemas dependent on direct dataset profiling and model outputs.
  Record assumed costs, lead times, dimensions, and penalties transparently.

## Priority and scope

The historical data platform provides inputs for forecasting and assortment,
then replenishment support and agreed analytical result APIs. Frontend data
integration, LLM/system integration, and final evaluation follow.

The Phase 3 implementation brief covers the assortment work in row 5,
the replenishment handoff in row 6, and the assortment read API in row 7.
The Phase 4 brief covers the dashboard integration in row 8.
Phase 4.1 audits the existing implementation and adds English/Turkish
localization ahead of final integration. [Audit findings](phase-4.1-quality-audit.md)

The current frontend is sufficient as a prototype. Visual polish, new pages,
authentication/admin/settings, additional algorithms, and production
infrastructure are not priorities. Scenario Analysis and historical scenario
migration remain optional/secondary and are not prerequisites for the core work.

## Work organization

Keep `main` as the stable shared state. Use simple feature branches, for example:

- `feature/ceng1-data-layer`
- `feature/ceng1-forecasting`
- `feature/ceng1-optimization`
- `feature/ceng1-api`

This is a recommendation, not a complex branching policy. No branch, commit,
remote, or deployment is created as part of this documentation realignment.
