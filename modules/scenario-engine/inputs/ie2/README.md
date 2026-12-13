# Inputs from IE-2 (Report No. 4)

`alloc_tab.csv` is an unchanged copy of `modules/ie2/report4/alloc_tab.csv` from
IE-2's branch `feature/ie2-report4` (commit `8c853fc`, 9 Dec 2026, Ecemsu Turgut).
It is IE-2's proposal and has not been confirmed in the shared IE-2 contract.

Columns used by the scenario engine (Report No. 5):

| Column | Meaning (from IE-2) | Use here |
| --- | --- | --- |
| `pid`, `name`, `abc` | product, name, ABC class | product key |
| `dp_5/wk Mon-Fri`, `dp_3/wk Mon-Wed-Fri`, `dp_2/wk Mon-Thu`, `dp_1/wk Mon` | slots per product from IE-2's slot-allocation knapsack (Dynamic Programming, 32 slots) for each visit schedule | slot-allocation scenarios |
| `s_abc_MWF` | reorder point s (units) of IE-2's periodic-review `(R,s,S)` rule with ABC service targets, Mon-Wed-Fri visits | `(s,S)` policy scenario |
| `cap_nom`, `cap_phys`, `S_MWF` | recorded and physical slot capacity, order-up-to level S | reference only: the engine keeps the recorded capacities of the August 2008 slot plan, so S = recorded fill target of the product's slots |

Data type: model-generated (IE-2 optimisation and policy results).
