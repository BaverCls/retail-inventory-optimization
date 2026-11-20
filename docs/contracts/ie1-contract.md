# IE-1 Integration Contract

Status: Pending — interface details require owner/consumer confirmation.

Aligned to finalized Progress Report No. 1. IE-1 leads problem definition,
literature review, forecasting methodology, and forecasting evaluation. CENG-1
implements Holt-Winters and Gradient Boosting according to the agreed methodology;
CENG-2 integrates approved structured outputs into the analytical interface.

## Demand forecasting

| Item | Agreement |
| --- | --- |
| Input | TBD |
| Output | TBD |
| Invocation method | TBD |
| Data requirements | TBD |
| Persistence requirements | TBD |
| Dashboard requirements | TBD |

Chronological splitting, leakage prevention, MAPE and MASE are methodological
requirements. Exact inputs, horizon, aggregation, settings, evaluation windows,
scaling/baseline and zero/low-demand handling remain subject to IE-1 confirmation.
See [methodology](../methodology.md). The CENG-1 prototype now runs the approved
model families on canonical weekly sales and exposes persisted results through
its [forecasting read API](../api/api-design.md#forecasting-api). Its
[implementation settings](../forecasting.md) are review inputs. The interface
agreements in this contract remain pending with IE-1 and consumers.

## Related responsibilities

Assortment and replenishment formulation/planning belong to IE-2; their pending
interface sections are now in [the IE-2 contract](ie2-contract.md). LLM/Text-to-SQL
and final integration/testing belong to [CENG-2](ceng2-contract.md). This corrects
the initial skeleton's ownership split without finalizing any API schema.

## Open decisions

- Confirm prepared input/output structures, identifiers, units, time granularity,
  validation, and handling of incomplete/assumed data after dataset profiling.
- Confirm forecasting settings and evaluation details with IE-1 and CENG-1.
- Confirm invocation, errors/versioning, persistence, and consumer requirements
  with CENG-1, IE-2 planning, and CENG-2 analytical integration.

Detailed methodology and shared payload approval remain with the owners and
consumers listed above.
