# IE-2 Integration Contract

Status: IE-2 approved the 32-slot allocation, `(s,S)` results and their cost and
service assumptions on 2026-12-20, as reported by the project team. The published
interface is implemented.

Aligned to finalized Progress Report No. 1. IE-2 leads assortment optimization
formulation, inventory replenishment planning, and operational performance
analysis. CENG-1 implements the agreed Greedy/Dynamic Programming Knapsack methods
and supporting replenishment logic when required by IE-2's design. Full
replenishment ownership does not transfer to CENG-1.

## Assortment optimization

| Item | Agreement |
| --- | --- |
| Input | Saved Report 4 forecast handoff and the submitted IE-2 product parameters |
| Output | DP and Greedy slots per product, with expected gross profit, for 1, 2, 3 and 5 visits per week |
| Invocation method | Offline replay, then `python -m app.services.publish_ie2 <platform_plan.json>` |
| Persistence requirements | Append-only `ie2_runs`, linked to the exact forecast run |
| CENG-2 requirements | Read access through `retail_reporting.plans` |

The decision is the number of slots per product, from 0 to 5, within 32 slots.
The objective is expected gross profit over 13 weeks. Demand per visit uses the
IE-1 mean and residual uncertainty. Slot capacity is the 95th percentile of
end-of-visit stock per slot in 2008 before the test period. DP is exact and
Greedy adds the slot with the largest gain.
[Implementation](../../modules/ie2/report4/sim.py)

The [CENG-1 prototype](../optimization.md) can run both algorithms on explicit
coefficients and store a comparison for review. Its CLI and read API describe the
CENG-1 implementation. It uses a separate 0/1 formulation with a provisional
20-slot budget and is not the approved IE-2 result.

## Replenishment

| Item | Agreement |
| --- | --- |
| Input | Allocated slots, physical slot capacity, IE-1 mean and residual uncertainty, ABC class and visit schedule |
| Output | `reorder_point`, `target_stock` and simulated performance for each schedule |
| Invocation method | Published in the same bundle as the allocation |
| Persistence requirements | Append-only `ie2_runs` |
| CENG-2 requirements | Read access through `retail_reporting.plans` and `retail_reporting.policies` |

The policy is periodic review `(R,s,S)`. `d` and `sigma` are the
daily demand mean and uncertainty derived from the weekly IE-1 values. `z` is the
normal quantile of the service target.

| Parameter | Approved rule | Basis |
| --- | --- | --- |
| Review period `R` | 7 / visits per week | Visit schedule |
| Order-up-to level `S` | Slots × physical slot capacity | Derived |
| Reorder point `s` | `ceil(d × R + z × sigma × sqrt(R))`, capped at `S` | IE-1 forecast and service target |
| Service targets | 95% (A), 90% (B), 85% (C) cycle service | Assumption |
| Lead time | 0 days; the operator refills during the visit | Observed practice |
| Visit cost | 10 per visit | Assumption |
| Refill cost | 0.10 per product refilled | Assumption |
| Holding cost | 25% of unit cost per year | Assumption |
| Lost sales penalty | Lost unit margin, without goodwill cost or substitution | Assumption |

IE-2 reports costs in USD. The source workbook does not state a currency. Approval
does not turn these assumptions into observed data. Publication rejects a plan
whose `s` exceeds `S`.

## Operational definitions

IE-2 defines these measures in its Report 4 analysis. The slow-moving and
dead-stock thresholds are IE-2 proposals.

| Item | Lost sales | Dead stock |
| --- | --- | --- |
| Definition | Reconstructed demand not served in the simulation | More than 13 weeks of cover at the test-period sales rate, or no sale for at least 4 consecutive weeks on the shelf |
| Calculation owner | IE-2, `sim.py` | IE-2, `step4.py` |
| Persistence | Per schedule in the published plan | `ie2_product_diagnostics`, linked to the published plan |

A slow-moving product sells less than one unit per operator visit. Distinguish
observed sales and inventory, derived estimates and assumed parameters.

Publish the diagnostics after the plan with
`python -m app.services.publish_ie2_diagnostics modules/ie2/report4/step4_products.csv`.
The command checks the products, planning classes and recorded test-period sales.

## Related responsibilities and open decisions

LLM/Text-to-SQL is now documented in [the CENG-2 contract](ceng2-contract.md),
not assigned to IE-2. See [methodology](../methodology.md) for confirmed scope.

- Coordinate any change to the formulas, parameters or published output first.

## Report 4 inputs from IE-1

The historical `GET /api/v1/forecasting/report-4/runs/{run_id}/handoff`
returns the candidates recorded at the last visit before the test window.
IE-1 and IE-2 supplied the methodology and experimental reference material.
CENG-1 integrated these upstream forecast inputs. The approved IE-2 plan uses them.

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
classes, for comparability. The application publishes verified historical replay bundles with
`python -m app.services.publish_ie2 <platform_plan.json>`. The append-only run
references the exact saved forecast handoff. Both React tabs read
`GET /api/v1/ie2/plan`, which returns a saved run with schedule comparisons,
allocations and paired reorder thresholds and targets. This runs no solver on
request. Historical assumptions are identified in the presentation.
