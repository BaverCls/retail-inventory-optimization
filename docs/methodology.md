# Project methodology

Basis: finalized Progress Report No. 1, as summarized in the supplied project
realignment brief. The report governs scope,
methodology, and responsibilities; [contracts](contracts/) govern agreed
cross-component interfaces. See [current status](planning/status.md).

## Scope and collaboration

Build a reproducible academic decision-support prototype for one retail location
and approximately 20–30 products using historical retail data. Integrate
established methods; do not claim novel optimization theory. Balance model
complexity with feasibility. The existing frontend supports results display and
demonstration; a complex frontend is not the core academic contribution.

| Contribution | Primary responsibility |
| --- | --- |
| Problem definition, literature review, forecasting methodology/evaluation | IE-1 |
| Assortment formulation, replenishment planning, operational analysis | IE-2 |
| Preprocessing, forecasting/optimization software, database, supporting infrastructure | CENG-1 |
| LLM analytics, Text-to-SQL, system integration and testing | CENG-2 |

IE methodology/formulation -> CENG-1 implementation -> structured results/data
storage -> application and evaluation. This is a collaboration flow, not a
mandatory runtime sequence. CENG-1 does not redefine IE methodology; IE-2 retains
replenishment planning even when CENG-1 implements supporting technical logic.

## 1. Data preparation and exploratory analysis

The leading public dataset source is the Conlon & Mortimer replication package.
Candidate files are `vv_snacks.parquet`, `vvi_all.parquet`, and
`product_data.parquet`; the current retail-point filter is `pos_id == 9561`.
The project uses a curated workbook prepared from that package. Its fields are
[profiled](data/dataset-profile.md). See [data guidance](../data/README.md).

CENG-1 implements preparation in coordination with IE analytical requirements:

- Inspect schemas, keys, coverage, units, and the target location/product scope.
- Check missing values, duplicates, inconsistent formats, and outliers.
- Agree and document time aggregation, exploratory analysis, ABC/Pareto analysis,
  and slow-moving product identification. Thresholds, classification basis, and
  treatment rules require confirmation; they are not implied by these names.
- Preserve raw originals and make cleaning/transformation reproducible.

Keep observed records, derived values, model-generated outputs, and assumptions
distinguishable. Missing holding/ordering costs, lead times, shelf dimensions,
lost-sales penalties, or other operational values may be supplied as explicit,
reviewed assumptions. Do not present assumed values as measured data, or silently
equate observed sales with unconstrained demand. The
[data dictionary](data/data-dictionary.md) records provenance and limitations.

## 2. Demand forecasting

IE-1 defined the Report 4 weekly comparison of Naive, Seasonal Naive, damped
Holt or seasonal Holt–Winters, and global LightGBM. CENG-1 implemented the
historical rolling-origin evaluation at one and four weeks, with explicit
calendar origins and only origin-available price features. The 13-week
fixed-origin planning run uses the pre-test visit to identify its candidate
products. Its forecasts and in-sample residual uncertainty feed the documented
IE-2 handoff.

Report MAE, MASE, MAPE, WAPE and Bias with coverage, failure and denominator
information. Retrospective ABC classes support descriptive analysis. Training
ABC classes use a pre-test revenue cutoff. Empty-slot flags identify a subset
of observed sales without estimating lost sales. The technical audit records
the supplied evidence, the reproduced experiment and the corrected run.
[Forecasting methodology](forecasting.md) ·
[Phase 5.1 audit](planning/phase-5.1-forecasting-audit.md)

## 3. Assortment optimization

IE-2 defines the capacity-constrained **Knapsack** formulation and operational
interpretation. CENG-1 implements the agreed **Greedy heuristic** and
**Dynamic Programming** approaches.

Compare objective function value, capacity utilization, and computational
performance on agreed inputs. IE-2's approved model assigns 0 to 5 slots per product
within 32 slots to maximize expected gross profit. The earlier 20-slot 0/1
comparison is a CENG-1 prototype. [Formulation](contracts/ie2-contract.md#assortment-optimization)
No additional optimizer or detailed planogram
optimization is included in scope.

## 4. Inventory replenishment planning

The methodological policy is **`(s,S)`**: `s` denotes a reorder point and `S` an
order-up-to level. IE-2 owns replenishment formulation/planning and operational
interpretation. CENG-1 may implement supporting logic, persistence, and integration
when the agreed design requires it.

Planning considers demand forecasts, lead times, inventory costs, service level,
estimated lost sales, and explicit safety-stock assumptions where necessary.
IE-2 approved the review-period rule, service targets and cost assumptions on
2026-12-20. [Formulas and assumptions](contracts/ie2-contract.md#replenishment)

## 5. LLM-assisted analysis

CENG-2 implements the LLM-assisted analytical component and Text-to-SQL. It is
**read-only, explanatory, and non-autonomous**. It may query agreed structured
sales, forecasts, optimization/planning results, summarize outputs, and explain
them. It must not calculate forecasts, solve optimization models, or autonomously
change inventory decisions.

The shared application uses Gemini to plan a bounded query, which the backend
compiles to parameterized SQL over approved views. It returns the matching rows
with a written explanation whose numbers are checked against them.
[Interface and controls](contracts/ceng2-contract.md#llm-analyst)

## 6. System integration and evaluation

CENG-1 supplies prepared data, database management, agreed analytical software,
and supporting API/frontend connections. CENG-2 leads final system integration
and testing in collaboration with all contributors.

Validate data quality and reproducibility, forecasting comparisons, optimization
value/capacity/runtime comparisons, operational results, read-only analytical
access, and end-to-end consistency. Baseline selection, test cases, evaluation
windows, and acceptance criteria require agreement with the relevant IE owners
and CENG-2. Document limitations and assumptions in the final report/presentation.

The dashboard reads saved results through the API. Scenario
Analysis is optional/secondary/experimental and requires reconfirmation before
it becomes a required evaluation deliverable.

See the [literature review](literature-review.md),
[system overview](architecture/system-overview.md), and
[CENG-1 development roadmap](planning/ceng1-roadmap.md).
