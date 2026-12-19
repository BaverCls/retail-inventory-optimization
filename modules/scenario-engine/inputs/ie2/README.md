# Inputs from IE-2 (Report No. 4)

`alloc_tab.csv` is an unchanged copy of `modules/ie2/report4/alloc_tab.csv` from
IE-2's branch `feature/ie2-report4` (commit `8c853fc`, 9 Dec 2026, Ecemsu Turgut).
It is IE-2's proposal and has not been confirmed in the shared IE-2 contract.

Columns used by the scenario engine (Report No. 5):

| Column | Meaning (from IE-2) | Use here |
| --- | --- | --- |
| `pid`, `name`, `abc` | product, name, ABC class | product key |
| `dp_5/wk Mon-Fri`, `dp_3/wk Mon-Wed-Fri`, `dp_2/wk Mon-Thu`, `dp_1/wk Mon` | slots per product from IE-2's slot-allocation knapsack (Dynamic Programming, 32 slots) for each visit schedule | slot-allocation scenarios |
| `s_abc_MWF` | IE-2 reorder point s (units), estimated using its observed visit frequency and ABC targets | threshold in the Group E three-visit what-if |
| `cap_phys`, `S_MWF` | IE-2 physical units per slot and order-up-to level S | both Group E policies use the same physical shelf; its targets must equal `S_MWF` and satisfy `0 ≤ s ≤ S` |

Groups A–D keep the recorded August 2008 capacities. Group E compares two
policies on the same IE-2 physical shelf. Its visit schedule and demand model
belong to the Sandbox experiment. The refreshed IE-1 forecast replay produced
an identical `alloc_tab.csv` for this dataset. The saved scenario JSON records the
allocation, workbook and calibration SHA-256 fingerprints.

Data type: model-generated (IE-2 optimisation and policy results).
