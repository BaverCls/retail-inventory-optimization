# Assortment optimization and comparison

CENG-1 compares two 0/1 Knapsack algorithms using one validated input. For each
product, choose a binary decision $x_i$ to maximize $\sum_i v_i x_i$ subject to
$\sum_i w_i x_i \le C$. The manifest supplies the contribution $v_i$, the
capacity requirement $w_i$, and the total budget $C$. IE-2 defines their
operational meaning, units, coefficients and candidate policy.
[Methodology](methodology.md) · [IE-2 contract](contracts/ie2-contract.md)

## Input and execution

Run the comparison CLI from the repository root after migrating PostgreSQL.
The manifest chooses the budget, input mode and, for explicit values, input
provenance. The CLI prints the run ID, provenance, capacity, counts, metrics,
gap and commit status. The UUID passed to `--forecast-run` identifies
an existing saved forecast.

```powershell
$forecastRunId = (.\.venv\Scripts\python.exe -m app.services.forecasting | ConvertFrom-Json).run_id
.\.venv\Scripts\python.exe -m app.services.optimization --input data/reference/assortment-forecast-demo.json --forecast-run $forecastRunId
```

The first command creates a full-catalog, four-week forecast. Set
`$forecastRunId` to an existing equivalent run to reuse it. The machine 9561
snapshot anchors on the reporting week of 2009-02-16 and uses the forecast
weeks from 2009-02-23 through 2009-03-16. Reusing the same inputs reproduces the
selection and objective. The run ID, creation time and measured runtimes vary.
[Forecast execution](forecasting.md#execution-and-storage)

An explicit manifest supplies the coefficients directly. This single-product
manifest illustrates the format with provisional coefficients.

```json
{
  "mode": "explicit",
  "total_capacity": 1,
  "contribution_unit": "demo points",
  "capacity_unit": "demo positions",
  "approval_status": "provisional",
  "provenance": {
    "candidate_policy": "Single catalog product for the format example",
    "contribution": {"kind": "assumed", "description": "Illustrative coefficient"},
    "capacity_requirement": {"kind": "assumed", "description": "Illustrative requirement"},
    "total_capacity": {"kind": "assumed", "description": "Illustrative budget"}
  },
  "candidates": [{"product_id": 155, "contribution": "1.25", "capacity_requirement": 1}]
}
```

Source kinds are `observed`, `derived`,
`model_generated`, `assumed`, and `ie2_supplied`.
`approved` is an operator attestation that requires an IE-2 approval
reference and sources without demonstration assumptions. A forecast-derived
external submission should supply `--forecast-run`. The CLI requires it
when a source is marked `model_generated` and checks the run exists.
The explicit manifest retains the submitted coefficients and their provenance.

Product IDs must be unique catalog keys. Use one documented discrete capacity
unit for the budget and all weights. Weights must be positive integers and
may exceed the budget. Budget values from 0 through 100,000 are supported.
Fractional capacity inputs require exact upstream conversion to a common unit.
Contributions accept signed decimal strings or JSON integers, with up to
12 integer and 6 fractional digits. Missing, inexact or non-finite values fail
validation. Both solvers skip zero or negative contributions and products that
individually exceed the budget. Empty explicit inputs and zero capacity return
empty solutions. A positive candidate that fits is eligible for the DP grid.
The grid limit is 2 million cells, calculated as eligible candidate count
times (capacity + 1).

## Algorithms and metrics

- **Greedy** sorts by descending exact contribution-to-capacity ratio, breaking
  ties by ascending product ID. It takes each candidate once if it fits in the
  remaining budget. For $N$ submitted and $n$ eligible candidates, filtering
  and selection take $O(N + n \log n)$ time and $O(n)$ memory. Greedy is a
  heuristic.
- **Dynamic Programming** processes products in ascending ID order. A single
  objective row is updated in descending capacity order. A decision row per
  product lets the solver backtrack from the full budget and reconstruct the
  selection. Objective ties retain the state from before the current product.
  For eligible count $n$ and capacity $C$, the grid uses $O(nC)$ time and
  memory, with one byte per reconstruction cell plus the $O(C)$ objective
  row. Filtering and sorting add $O(N + n \log n)$ time. Both algorithms
  calculate objective totals exactly in millionths.
- **Comparison** uses exact optimum minus Greedy objective for the absolute
  difference. Relative gap is that difference divided by the exact optimum,
  or null if the optimum is zero. A lower DP objective aborts the run. Capacity
  utilization is used capacity divided by the budget and is null for zero budget.
  Runtime is measured in nanoseconds across each solver's filtering, ordering,
  and selection, including DP reconstruction. It excludes validation,
  summarization and database access. Single-run timings vary with the environment.

## Forecast-backed demonstration

The starting pool is the products assigned to slots at the final recorded
visit. A product is eligible if it is active in the referenced forecast run,
has a valid preferred model with successful evaluation and future fit, and
has one finite nonnegative prediction for each expected week. A run anchored
to a different reporting week is rejected. The adapter records each excluded
latest-visit product with its reason. Historical catalog products outside the
final visit are outside the starting pool. The adapter makes no substitutions
for unavailable predictions. It sums the stored forecasts across the horizon
and rounds the sum once to six decimal places using half-even rounding.

The forecast sum is a model-generated sales estimate, used as the provisional
contribution. It has no monetary unit. Historical sales may be stockout-censored.
The number of slot assignments per product is derived from the final visit
and used as a capacity proxy. The manifest's budget of 20 recorded slot positions
is assumed. The workbook's separate `capacity` field measures units
of stock per slot. Forecast dates describe the 2009 snapshot's planning horizon.

The live Supabase demonstration on 2026-11-28 used forecast run
`a57bb067-66b5-442b-b49c-2a9072710bba` for optimization run
`f20dfda3-800a-4428-b298-ffac89f6b534`. SQL verified 22 eligible
products from the 25 present on 2009-02-20. Product 6472's preferred future
refit failed to converge. Products 99909 and 99920 had no preference after
model evaluation failures. Both algorithms selected the same 16 products,
used 20 positions, and scored 551.051347 forecast sales units. The objective
gap was zero. The inputs and comparison remain provisional.

## Saved results and consumers

Revision `0003_assortment_optimization` saves one transaction per
successful comparison. It snapshots candidate values, catalog names, units,
provenance, source identifiers, warnings, exclusions, and implementation version.
Both algorithms reference those same coefficients and have separate results and
selection rows. Invalid or unavailable inputs fail before a completed run is
published. Use the CLI error or saved exclusion reasons to diagnose incomplete
inputs. [Database schema](database/schema.md#optimization-results) · [Read API](api/api-design.md#optimization-api)

The Planning workspace can map counts and capacity from the run and results,
and map each comparison row from `algorithm`, `objective_value`,
`capacity_used` and `runtime_ns`. Candidate rows supply catalog
IDs/names, contributions and weights. Selected flags come from membership in
the chosen algorithm's `selected_product_ids`. Catalog category can be
looked up by ID. The mock currently uses currency formatting, generic capacity
labels and preformatted timings. The eventual adapter should format the
run's declared units, parse decimal strings for presentation, and show the
approval status. The mock row set also has only one selection flag, so the
consumer needs to pick which algorithm's selection to display.

IE-2 still needs to approve the eligible pool, contribution definition and
values, capacity basis/budget/weights, any exact discretization and the Greedy
ranking. With the existing one-budget binary model, these are input and
configuration changes. A different ranking would require changing the Greedy
ordering. If the academic formulation needs additional constraints or another
decision variable, review the algorithm and shared contract with the owners.
Replenishment can use the catalog and saved run references once IE-2 supplies
its approved output contract. [Replenishment boundary](contracts/ie2-contract.md#replenishment)
