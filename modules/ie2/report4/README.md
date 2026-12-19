# IE-2 Progress Report No. 4: assortment, replenishment and performance analysis

Status: IE-2 analysis for Progress Report No. 4. The results below are IE-2's
proposal; the shared [IE-2 contract](../../../docs/contracts/ie2-contract.md)
is not changed by this folder and still needs team confirmation.

This folder holds the code, inputs and results of the IE-2 part of Report 4 for
vending machine 9561. It follows the joint decisions D1–D8 of IE-1 Report 4:
the last 13 weeks of the data (24.11.2008 – 20.02.2009) are the test period,
the 25 products on the machine at its start form the product set, and the
machine has 32 slots.

## What the analysis does

1. **Operator's real policy.** Fits the operator's implicit `(s,S)` refill rule
   from 2008 visit records and validates a visit-by-visit simulation of the test
   period (sales within 0.3%, refills within 2%, average stock within 3%).
2. **Slot allocation.** Solves the slot-allocation knapsack (up to 5 slots per
   product, 32 slots) with Dynamic Programming and Greedy for 1, 2, 2.85, 3 and
   5 visits per week, with physical and recorded slot capacity.
3. **Replenishment.** Compares fill-to-capacity, periodic-review `(R,s,S)` with
   ABC service targets and a cost-based refill rule, for fixed visit schedules
   and a telemetry trigger, with demand ×1, ×1.6 and ×2.
4. **Pareto, slow-moving products and dead stock** in the test period.

Main result: two visits per week with the DP slot allocation and the `(R,s,S)`
rule serve all test-period demand with 26 instead of 37 visits and 142 instead
of 329 product refills, and raise net contribution by 14.6% (visit cost
K = 10 USD). Details are in the report and the results workbook.

## Files

| File | Content |
| --- | --- |
| `sim.py` | Data preparation, demand reconstruction, knapsack (DP/Greedy), simulation engine |
| `step1.py` | Optional checks: replication of IE-1's knapsack, demand reconstruction |
| `step2.py` | Fits the operator refill rule and validates the simulation → `op_rule.csv` |
| `step3.py` | All scenarios → `results.pkl`, `per_product.pkl`, `alloc_tab.csv`, `alloc_info.json` |
| `figs.py` | Figures 1–3, lost-sales curve (`curve.csv`), k/h sensitivity (`sens_kh.csv`) |
| `step4.py` | Pareto (ABC), slow-moving products, dead stock → `step4_products.csv`, `step4_summary.json`, `fig4_pareto.png` |
| `build_results_xlsx.py` | Results workbook `IE2_Report4_Results_v2.xlsx` from the outputs above |
| `build_report.py`, `content.py` | Report text and the script that writes it into `IE-2_Progress_Report_4.docx` |
| `assort.csv` | Input from IE-1 (hand-off table: forecast, σ, margin, capacity, slots, ABC class) |
| `IE2_Report4_Results_v2.xlsx` | Results workbook for the project database and the LLM analyst (sheet `README` explains every column) |
| `IE-2_Progress_Report_4.docx` | IE-2 Progress Report No. 4 |

## Running

From this folder, with Python 3.11+ and `requirements.txt` installed:

```powershell
python step2.py
python step3.py
python figs.py
python step4.py
python build_results_xlsx.py
python build_report.py   # optional: rewrites the report text from content.py
```

`sim.py` reads the curated workbook `data/reference/Otomat_9561_Veri_Seti.xlsx`
of this repository; a local `data.xlsx` in this folder overrides it. Running the
scripts from the repository copy reproduces every committed CSV/JSON output
exactly. `*.pkl` files are intermediate and not committed.

## Replay with a saved Report 4 forecast

Use the [Windows reproduction guide](../../../docs/planning/final-integration-qa.md#windows-reproduction)
to export a dated Report 4 handoff and run the existing IE-2 scripts in a fresh
directory. The adapter validates the cohort, cutoff and planning horizon. It
refreshes only the forecast and residual uncertainty columns for the submitted
experiment and records the source run in `input_provenance.json`. The original
CSV and submitted results remain available for the report comparison.

## Data types and assumptions

Observed: sales, stock and refills of the team workbook. Derived: physical slot
capacity, reconstructed (censored) demand, fitted operator rule. Model-generated:
IE-1 forecasts, slot allocations, simulated scenario results. Assumed: visit,
handling and holding costs, service targets, and the slow-moving and dead-stock
thresholds. Every assumption is listed in the `Assumptions` sheet of the results
workbook and in Table 1 of the report.
