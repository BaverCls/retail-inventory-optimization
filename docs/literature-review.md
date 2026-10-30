# Literature review

Aligned to the finalized Progress Report No. 1 as summarized in the realignment
brief. IE-1 leads literature review and problem definition; IE-2 contributes
assortment/replenishment formulation and operational interpretation.

## Positioning

This project integrates established forecasting, capacity-constrained assortment,
replenishment, and analytical-interface methods into a practical prototype for a
single location and approximately 20–30 products. It does not claim new
optimization theory or reproduce every model in the cited literature. Model
complexity must remain compatible with available data and academic feasibility.

## Required areas and core references

### Integrated assortment, shelf space, and replenishment planning

Hübner, A., & Kuhn, H. (2024). *Decision support for managing assortments, shelf
space, and replenishment in retail*. Flexible Services and Manufacturing Journal,
36, 1–35. [Publisher / DOI](https://doi.org/10.1007/s10696-023-09492-z).

The study connects assortment choice, shelf allocation, and replenishment
constraints in retail decision support. It motivates treating the project's
components as related decisions rather than isolated screens. Its richer demand
and restocking model is background, not an additional implementation commitment.
The citation uses the 2024 journal issue year; the article appeared online in 2023.

### Retail shelf-space planning and optimization

Bianchi-Aguiar, T., Hübner, A., Carravilla, M. A., & Oliveira, J. F. (2021).
*Retail shelf space planning problems: A comprehensive review and classification
framework*. European Journal of Operational Research, 289(1), 1–16.
[Publisher / DOI](https://doi.org/10.1016/j.ejor.2020.06.018).

The review organizes shelf-space planning models and their demand/operational
considerations. It supports explaining the trade-off between detailed modeling
and practical applicability. Here, a limited capacity-constrained assortment
formulation keeps the prototype manageable; detailed planogram optimization is
outside the agreed scope.

### Joint assortment, replenishment, and shelf-space optimization

Hariga, M. A., Al-Ahmari, A., & Mohamed, A.-R. A. (2007). *A joint optimisation
model for inventory replenishment, product assortment, shelf space and display
area allocation decisions*. European Journal of Operational Research, 181(1),
239–251. [Publisher / DOI](https://doi.org/10.1016/j.ejor.2006.06.025).

The paper jointly addresses assortment, replenishment, and shelf/display space
under physical constraints. It motivates coordination between IE-2's planning
formulation and the implemented data/decision components. The project does not
claim to implement this paper's complete integrated optimization model.

### Demand estimation and assortment optimization under substitution

Kök, A. G., & Fisher, M. L. (2007). *Demand Estimation and Assortment Optimization
Under Substitution: Methodology and Application*. Operations Research, 55(6),
1001–1021. [Publisher / DOI](https://doi.org/10.1287/opre.1070.0409).

The paper studies assortment and inventory decisions when unavailable products
can induce substitution. It motivates caution when interpreting observed sales
as demand and discussing stockouts or lost sales. Citing it does not authorize
adding a substitution-estimation model or adopting its heuristic in place of the
project's agreed Greedy/Dynamic Programming Knapsack comparison.

## Implications for this prototype

- Explain the connections between demand, shelf capacity, assortment, and
  replenishment while implementing the agreed methods in [methodology](methodology.md).
- Separate reported observations, derived/model outputs, and operational
  assumptions; disclose limitations of the profiled dataset and simplified models.
- Evaluate practical results and computational feasibility without implying that
  a small academic prototype reproduces the cited studies' empirical findings.
- Keep the LLM as an explanatory layer over structured results, not a replacement
  for forecasting or optimization software.

Bibliographic details and scope summaries were checked against publisher or
author-institution records. These are short relevance summaries, not a claim of
replicating the papers or a complete critical appraisal of their full methods.
