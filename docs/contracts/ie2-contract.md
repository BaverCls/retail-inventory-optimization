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
