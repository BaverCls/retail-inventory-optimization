# IE-2 formulation and operational analysis

IE-2 leads assortment optimization formulation, inventory replenishment planning,
and operational performance analysis under finalized Progress Report No. 1.
The methodological basis is capacity-constrained Knapsack (Greedy / Dynamic
Programming comparison) and an `(s,S)` inventory policy.

CENG-1 implements the agreed optimization methods and may supply supporting
replenishment software when required. IE-2 retains mathematical/operational
formulation and replenishment-planning ownership. CENG-2, rather than IE-2, owns
LLM-assisted analytics, Text-to-SQL, system integration, and testing.

Use this area primarily for IE-2 formulations, operational definitions, analysis,
and supporting artifacts. Internal organization may adapt to dataset/model needs;
directories are responsibility boundaries, not rigid technical restrictions.
Coordinate shared data and interfaces before changes and preserve others' work.

Exact objectives, capacity/profit inputs, parameter formulas, safety stock,
service-level/lost-sales/dead-stock definitions, inputs/outputs, and persistence
remain pending confirmation. Do not turn mock screen values or reported dataset
fields into mathematical rules.

## Contributions

- [Progress Report No. 4](report4/README.md): operator refill rule, slot
  allocation (DP/Greedy), `(R,s,S)` replenishment, visit-frequency scenarios,
  Pareto/slow-moving/dead-stock analysis, and the results workbook.

See [methodology](../../docs/methodology.md) and the pending
[IE-2 contract](../../docs/contracts/ie2-contract.md). Expose agreed contributions
through documented contracts/adapters rather than private implementation imports.
