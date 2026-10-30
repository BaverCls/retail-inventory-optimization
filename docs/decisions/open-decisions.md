# Open decisions

Scope and roles follow finalized Progress Report No. 1 as summarized in the
realignment brief. The approximately 20–30-product single-location focus,
Holt-Winters/Gradient Boosting, Greedy/Dynamic Programming Knapsack, `(s,S)`, and
CENG-2 LLM/Text-to-SQL responsibility are confirmed methodological direction.
They are not unresolved feature choices, but their detailed implementation and
public contracts still need confirmation.

| Decision Required | Status | Coordination |
| --- | --- | --- |
| Exact dataset archive/version, access/usage terms, file schemas and semantics; verify `pos_id == 9561` and the working product subset | Pending direct profiling of the leading Conlon & Mortimer source | CENG-1 with IE-1/IE-2 |
| Validated dictionary, keys, units, time aggregation, missing/outlier/duplicate treatment, provenance and explicit operational assumptions | TBD after profiling | CENG-1 with IE owners |
| Final PostgreSQL tables/relationships, persistence tooling, prepared/model/planning outputs and analytical views | TBD | CENG-1 with IE owners and CENG-2 |
| Forecast settings, split/horizon, features, MAPE/MASE zero-demand/scaling rules and evaluation baseline | TBD | IE-1 methodology/evaluation; CENG-1 implementation |
| Knapsack objective, contribution/profit coefficients, capacity units, constraints and DP discretization | TBD | IE-2 formulation; CENG-1 implementation |
| Exact `(s,S)` formulas/parameters, timing, lead times/costs, safety stock, service level, estimated lost sales and dead-stock rules/calculation assignment | TBD | IE-2 planning/operational analysis with implementers |
| Model input/output, invocation, errors/versioning, persistence and final business API contracts | TBD | Methodology owners, CENG-1, CENG-2 and consumers |
| Final LLM input/output/provider, permitted views, read-only access/query controls, errors and result handling | TBD | CENG-2 with CENG-1 |
| CENG-2 core implementation placement, handoffs, final integration/test cases, baselines and acceptance criteria | TBD | CENG-2 with all contributors |

## Optional work

Scenario analysis, historical replay, sweeps, and experiment/comparison work are
optional/secondary/experimental. Their continuation/ownership and any detailed
simulation contract require reconfirmation. Preserve useful code and the current
mock frontend page; do not make this work a prerequisite for the core roadmap.

Update relevant contracts with agreed details before changing shared structures
or interfaces. Do not infer missing rules from general inventory knowledge or
promote frontend fixtures and reported dataset fields into final decisions.
