# CENG-1 development roadmap

Basis: finalized Progress Report No. 1, as summarized in the realignment brief.
The phases express priorities and dependencies, not dates or a compulsory runtime
order. Phase 1 is complete through this documentation realignment; phases 2–10
remain planned.
See [implementation status](status.md) and [methodology](../methodology.md).

| Phase | Work | Deliverables / handoff |
| --- | --- | --- |
| 1. Documentation realignment | Align roles, literature, methodology, architecture descriptions, contracts, status, and roadmap | Complete; preserved working code and explicit pending decisions |
| 2. Dataset profiling and preparation plan | Obtain the Conlon & Mortimer package; inspect `vv_snacks.parquet`, `vvi_all.parquet`, `product_data.parquet`; verify `pos_id == 9561`; inspect missing values, duplicates, formats, outliers, keys and semantics; distinguish observed/derived/assumed fields | Dataset profile, validated data dictionary, preprocessing plan; confirm the approximately 20–30-product working subset |
| 3. Data pipeline and database | Implement reproducible preprocessing, cleaning and agreed aggregation; produce processed data; design/load PostgreSQL; validate row counts and relationships | Working pipeline, reviewed database schema, loaded test dataset, transformation and validation report |
| 4. Forecast implementation | Implement Holt-Winters and Gradient Boosting per IE-1; prepare inputs; chronological splitting and leakage prevention; calculate MAPE/MASE; compare and persist outputs where agreed | Forecasting module, evaluation results, stored forecasts; IE-1 confirms evaluation/settings and undefined-metric handling |
| 5. Assortment implementation | Implement the agreed Knapsack input layer, Greedy and Dynamic Programming per IE-2; use approved shelf-capacity and contribution/profit inputs; compare objective, utilization, runtime | Optimization module and comparison results; IE-2 confirms objective, units, constraints and discretization |
| 6. Replenishment support/integration | Support agreed `(s,S)` parameters, forecast connections, result storage and exposure | Integrated planning outputs as required by IE-2; exact formulas and parameter rules must be confirmed first |
| 7. Backend/API layer | Once data/model structures stabilize, expose agreed product, sales, inventory, forecast, optimization and planning results | Documented/tested approved APIs; retain the working `/health` skeleton; do not guess endpoint payloads |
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

Documentation correctness -> dataset/preparation -> database -> forecasting ->
assortment -> replenishment support -> API -> real frontend integration ->
LLM/system integration -> final evaluation.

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
