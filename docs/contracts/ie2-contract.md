# IE-2 Integration Contract

Status: Pending — interface details require owner/consumer confirmation.

Aligned to finalized Progress Report No. 1. IE-2 leads assortment optimization
formulation, inventory replenishment planning, and operational performance
analysis. CENG-1 implements the agreed Greedy/Dynamic Programming Knapsack methods
and supporting replenishment logic when required by IE-2's design. Full
replenishment ownership does not transfer to CENG-1.

## Assortment optimization

| Item | Agreement |
| --- | --- |
| Input | TBD |
| Output | TBD |
| Invocation method | TBD |
| Persistence requirements | TBD |
| CENG-2 requirements | TBD |

The agreed methodological basis is capacity-constrained Knapsack, comparing
Greedy and Dynamic Programming by objective value, capacity utilization, and
computational performance. Exact formulation, coefficients, capacity units,
input structures, and discretization remain subject to IE-2 confirmation.

The [CENG-1 prototype](../optimization.md) can run both algorithms on explicit
coefficients and store a comparison for review. Its CLI and read API describe the
CENG-1 implementation. The shared interface and academic formulation above
remain pending with IE-2 and consumers.

## Replenishment

| Item | Agreement |
| --- | --- |
| Input | TBD |
| Output | TBD |
| Invocation method | TBD |
| Persistence requirements | TBD |
| CENG-2 requirements | TBD |

The policy family is `(s,S)`. Exact formulas and parameter rules for reorder
point `s`, order-up-to level `S`, lead times, costs, safety stock, service level,
estimated lost sales, and replenishment timing remain **TBD** with IE-2.

An agreed delivery can refer to the canonical product and machine IDs and, when
used, the UUIDs of saved forecasts and assortment comparisons. CENG-1 can
resolve product, visit and stock observations through the [retail API](../api/api-design.md).
Historical ending stock and par levels retain their workbook meanings. Saved
future forecasts are model-generated sales estimates. IE-2 supplies the policy
inputs, approved output values, units, timing and operational definitions.
CENG-1 can validate references and the agreed output structure through the
replenishment adapter once the interface is confirmed.

This illustrative reference payload uses existing identifier shapes. Policy
fields and the required/optional status of run references remain TBD.

```json
{
  "pos_id": 9561,
  "product_id": 155,
  "forecast_run_id": "00000000-0000-4000-8000-000000000001",
  "optimization_run_id": "00000000-0000-4000-8000-000000000002"
}
```

## Operational definitions

IE-2 leads operational interpretation; exact calculation responsibilities and
interfaces are coordinated with CENG-1 and CENG-2. The following pending items
are preserved from the initial skeleton without adopting its old LLM ownership.

| Item | Lost sales | Dead stock |
| --- | --- | --- |
| Definition | TBD | TBD |
| Calculation owner | TBD | TBD |
| Persistence | TBD | TBD |

Distinguish observed sales/inventory, derived estimates, and assumed parameters.
Neither a mock screen nor an unprofiled dataset field settles these definitions.

## Related responsibilities and open decisions

LLM/Text-to-SQL is now documented in [the CENG-2 contract](ceng2-contract.md),
not assigned to IE-2. See [methodology](../methodology.md) for confirmed scope.

- Confirm the mathematical/operational details and required data with IE-2.
- Confirm input/output, invocation, errors, persistence, and consumers before
  implementing cross-module interfaces.
- Confirm operational metrics, calculation assignment, and how assumptions are
  recorded and interpreted in reports and the analyst.

Owner and consumer confirmation is required before finalizing a shared schema,
replenishment validation, persistence or exposure.

## Report 4 inputs from IE-1

The historical `GET /api/v1/forecasting/report-4/runs/{run_id}/handoff`
returns the candidates recorded at the last visit before the test window.
IE-1 and IE-2 supplied the methodology and experimental reference material.
CENG-1 integrated these upstream forecast inputs. Downstream adoption and
contract sign-off remain with IE-2 and relevant consumers.

| Fields | Meaning |
| --- | --- |
| `product_id`, `product_name`, `abc_class`, `classification_cutoff` | Canonical product identity and ABC calculated through the completed pre-test origin week. |
| `requested_method`, `actual_method`, `planning_status`, `planning_reason` | Configured Holt variant and explicit result. Failed fits have null forecasts. |
| `planning_origin`, `planning_cutoff`, `planning_horizon`, `forecast_week`, `forecast_total` | Last completed reporting week, exclusive source-time decision boundary, horizon, mean units per week and total predicted units. |
| `sigma_week`, `residual_count`, `residual_ddof` | Population standard deviation of the last up to 52 in-sample residuals, with count and `ddof=0`. |
| `zero_share_train`, `stockout_flagged_training_week_share` | Share of continuous training weeks with zero recorded sales and with at least one slot empty on arrival. |
| `slot_observations_pre8`, `empty_slot_observations_pre8` | Slot observation counts from the last eight training weeks. Their ratio represents an empty-slot observation rate. |
| `slot_capacity`, `unit_price`, `unit_cost`, `unit_margin` | Median observed capacity, price and cost in the same eight-week window, and price minus cost. Currency is unspecified. |
| `slots_observed`, `observed_slot_count`, `planned_visits_per_week` | Product and machine assignments at the last pre-test visit and observed eight-week average visit frequency. |
| `assortment_input_ready` | Indicates an available converged forecast, finite residual uncertainty and complete observed inputs. This is input readiness for review. |

The handoff keeps recorded test-period outcomes separate from planning
features. Cycle-frequency conversion, expected profit, demand distributions,
slot optimization, and `(s,S)` parameters remain with IE-2. The earlier
0/1 Knapsack demonstration continues to read prototype runs. [Technical audit](../planning/phase-5.1-forecasting-audit.md)

The [offline IE-2 replay](../../modules/ie2/report4/README.md#replay-with-a-saved-report-4-forecast)
uses the existing handoff to refresh weekly forecasts and residual uncertainty
for the submitted 25-product experiment. It records the forecast run and input
fingerprints and retains the other submitted experiment inputs, including ABC
classes, for comparability. The shared online output, persistence and dashboard
contract remain pending for revisions to the academic methodology. The current
application publishes verified historical replay bundles with
`python -m app.services.publish_ie2 <platform_plan.json>`. The append-only run
references the exact saved forecast handoff. Both React tabs read
`GET /api/v1/ie2/plan`, which returns a saved run with schedule comparisons,
allocations and paired reorder thresholds and targets. This runs no solver on
request. Historical assumptions are identified in the presentation.
