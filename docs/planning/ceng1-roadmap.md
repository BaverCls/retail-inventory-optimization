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
| 4. Forecast implementation | Implement Holt-Winters and Gradient Boosting per IE-1; prepare inputs; chronological splitting and leakage prevention; calculate MAPE/MASE; compare and persist outputs where agreed | Forecasting module, evaluation results, stored forecasts; IE-1 confirms evaluation/settings and undefined-metric handling |
| 5. Assortment implementation | Implement the agreed Knapsack input layer, Greedy and Dynamic Programming per IE-2; use approved shelf-capacity and contribution/profit inputs; compare objective, utilization, runtime | Optimization module and comparison results; IE-2 confirms objective, units, constraints and discretization |
| 6. Replenishment support/integration | Support agreed `(s,S)` parameters, forecast connections, result storage and exposure | Integrated planning outputs as required by IE-2; exact formulas and parameter rules must be confirmed first |
| 7. Backend/API layer | Expose historical overview, products, stock observations, and sales. Add agreed analytical result interfaces later. | Historical [read API](../api/api-design.md) implemented. Forecasting, optimization, and planning result interfaces remain TBD. |
| 8. Real frontend data integration | Replace presentation fixtures with API-backed data and analytical results; add agreed loading/error handling | Existing components/screens connected to real outputs; preserve useful UI rather than redesigning it |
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
