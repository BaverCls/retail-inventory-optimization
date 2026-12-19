# Open decisions

Scope and roles follow finalized Progress Report No. 1 as summarized in the
realignment brief. The approximately 20–30-product single-location focus,
Holt-Winters/Gradient Boosting, Greedy/Dynamic Programming Knapsack, `(s,S)`, and
CENG-2 LLM/Text-to-SQL responsibility are confirmed methodological direction.
The decisions below record what is settled and what remains open.

## Remaining

| Decision Required | Status | Coordination |
| --- | --- | --- |
| Bias reduction and Croston-type benchmark planned in IE-1 Report 4 | Open. Run them or record them as limitations in the final report. | IE-1 |
| Forecast metrics quoted in the final report | Open. The corrected application run differs slightly from the Report 4 tables. [Comparison](../planning/phase-5.1-forecasting-audit.md) | IE-1 with CENG-1 |
| Written analyst explanations and live Gemini evaluation | Open | CENG-2 |
| ABC, dead-stock and scenario coverage in the analyst | Open | CENG-2 with CENG-1 and IE-2 |
| Final system test cases and acceptance criteria | Open | CENG-2 with all contributors |

## Settled

| Decision | Outcome |
| --- | --- |
| Dataset, keys and quality rules | [Curated 9561 workbook](../data/dataset-profile.md) and [dictionary](../data/data-dictionary.md) |
| Database schema and persistence | [PostgreSQL schema](../database/schema.md) with Alembic |
| Forecast split, horizons, features and metrics | [Report 4 methodology](../forecasting.md) |
| Knapsack formulation, `(s,S)` rules, costs and service targets | Approved by IE-2 on 2026-12-20. [IE-2 contract](../contracts/ie2-contract.md) |
| Analyst provider, views and query controls | Implemented. [CENG-2 contract](../contracts/ceng2-contract.md) |

## Optional work

Scenario analysis, historical replay, sweeps, and experiment/comparison work are
optional/secondary/experimental. Their continuation/ownership and any detailed
simulation contract require reconfirmation. Preserve useful code and the current
mock frontend page; do not make this work a prerequisite for the core roadmap.

Update relevant contracts with agreed details before changing shared structures
or interfaces. Do not infer missing rules from general inventory knowledge or
promote frontend fixtures and reported dataset fields into final decisions.
