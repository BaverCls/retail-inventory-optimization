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

This document does not finalize a schema, prescribe numeric parameters, or
implement any optimization/replenishment behavior.
