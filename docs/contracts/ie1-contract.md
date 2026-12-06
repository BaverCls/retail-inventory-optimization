# IE-1 Integration Contract

Status: Report 4 methodology implemented. Shared consumer sign-off remains pending.

Aligned to finalized Progress Report No. 1. IE-1 leads problem definition,
literature review, forecasting methodology, and forecasting evaluation. CENG-1
implements Holt-Winters and Gradient Boosting according to the agreed methodology;
CENG-2 integrates approved structured outputs into the analytical interface.

## Demand forecasting

| Item | Implemented Phase 5.1 interface |
| --- | --- |
| Input | Canonical product IDs, Monday-dated weekly observed sales and pre-test visit and slot observations for machine 9561. |
| Evaluation output | Run UUID, origins, target dates, four model outcomes, product and subgroup metrics with coverage for the one- and four-week horizons. |
| Planning output | Separate 13-week fixed-origin forecast and typed IE-2 handoff for the pre-test visit candidates. |
| Invocation and storage | Explicit append-only historical CLI and separate analytical tables under the `report4-rolling-origin-v1` protocol. |
| Consumer access | Read-only historical forecast API and bilingual Demand Forecast protocol selector. The prototype API keeps its existing contract. |

The [forecasting methodology](../forecasting.md) defines scaling, zero handling,
leakage correction and source cutoffs. See the
[historical read API](../api/api-design.md#historical-report-4-forecast-api)
and the [IE-2 handoff](ie2-contract.md#report-4-inputs-from-ie-1).

## Related responsibilities

Assortment and replenishment formulation/planning belong to IE-2; their pending
interface sections are now in [the IE-2 contract](ie2-contract.md). LLM/Text-to-SQL
and final integration/testing belong to [CENG-2](ceng2-contract.md). This corrects
the initial skeleton's ownership split without finalizing any API schema.

## Open decisions

- IE-1 reviews the calendar-aligned price correction, convergence exclusions,
  and comparative interpretation when model coverage differs.
- Planning bias reduction, visit-frequency features and Croston-type
  intermittent-demand benchmarks remain research follow-up.
- IE-2 and CENG-2 review the historical payload and downstream uses.
