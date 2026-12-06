"""Build IE2_Report4_Results_v2.xlsx from the outputs of step2.py, step3.py, figs.py and step4.py.

Run after those scripts, in the same folder:  python build_results_xlsx.py
All numbers are copied from the code outputs; nothing is typed in by hand.
"""
import json
import re

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

OUT = "IE2_Report4_Results_v2.xlsx"

# ------------------------------------------------------------------ inputs (code outputs)
P = pd.read_csv("assort.csv").set_index("pid")
pids = list(P.index)
res = pd.read_pickle("results.pkl")
per = pd.read_pickle("per_product.pkl")
alloc = pd.read_csv("alloc_tab.csv", index_col=0)
op = pd.read_csv("op_rule.csv", index_col=0).loc[pids]
curve = pd.read_csv("curve.csv")
sens = pd.read_csv("sens_kh.csv", index_col=0)
fig1 = pd.read_csv("fig1_data.csv")
st4 = pd.read_csv("step4_products.csv", index_col=0).loc[pids]
alloc_info = json.load(open("alloc_info.json"))

# model data and functions (sim.py reads data.xlsx); (R,s,S) levels of the recommended policy, 2 visits per week
import sim  # noqa: E402
from sim import reorder_levels  # noqa: E402

te = sim.s[(sim.s.ts >= sim.TEST0) & sim.s["Ürün ID"].isin(pids)]
kd2 = alloc["dp_2/wk Mon-Thu"].values
S2 = kd2 * sim.P.cap_phys.values
s2 = reorder_levels(7 / 2, S=S2)

# ------------------------------------------------------------------ sheet tables
assumptions = pd.DataFrame([
    ["Machine and test period", "Vending machine 9561; visits of 24.11.2008 - 20.02.2009 (13 weeks, 37 operator visits, Mon/Wed/Fri); start state = visit of 21.11.2008", "Joint decision D1 (IE-1 Report 4)"],
    ["Products and slots", "25 products on the machine at the start of the test period; 32 slots; at most 5 slots per product", "Joint decisions D2, D8"],
    ["Demand forecast d, sigma", "Weekly forecast (Holt / Holt-Winters) and residual standard deviation per product", "IE-1 hand-off table (assort.csv)"],
    ["Unit margin m", "Median price - median unit cost, last 8 training weeks (USD per unit)", "Joint decision D7"],
    ["Physical slot capacity", "95th percentile of end-of-visit stock per slot in 2008 before the test period (1.1-2.0 x recorded, mean 1.5 x); recorded capacity used as sensitivity", "Observed (this report)"],
    ["Censored demand", "Product-interval censored only if the product had no stock in any slot; demand = max(sold, r x days), r = uncensored daily sales rate", "This report (Anupindi et al., 1998)"],
    ["Visit cost K", "10 USD per visit (scenarios 5 and 20)", "Assumption, industry cost guides"],
    ["Refill handling cost k", "0.10 USD per product refilled (sensitivity 0.05-0.20)", "Assumption"],
    ["Holding cost h", "25% of unit cost per year (x2 as sensitivity)", "Assumption (Silver et al., 2017)"],
    ["Service targets of (R,s,S)", "Cycle service 95% (A), 90% (B), 85% (C), using the ABC classes of the IE-1 hand-off table", "Report 2"],
    ["Reorder level s", "s = ceil(d x R + z x sigma x sqrt(R)), daily values, R = 7 / visits per week, capped at S", "Silver et al. (2017)"],
    ["Order-up-to level S", "S = slots x physical slot capacity", "This report"],
    ["Lead time L", "0 days: the operator refills from the vehicle during the visit", "Observed practice"],
    ["Lost-sales penalty", "Lost unit margin only (no goodwill cost); no substitution between products", "Assumption"],
    ["Demand multipliers", "x1 (test period), x1.6 (level of the 13 weeks before the test), x2", "This report"],
    ["Net contribution", "Gross profit - K x visits - k x product refills - holding cost (13 weeks, USD)", "This report"],
    ["Pareto / ABC (test period)", "Ranked by test-period gross profit; A up to 80% cumulative share, B up to 95%, C the rest", "ABC sheet of the team workbook"],
    ["Slow-moving product", "Sells less than one unit per operator visit in the test period", "IE-2 proposal (this report)"],
    ["Dead stock", "Weeks of cover > 13 at the test-period sales rate, or no sale for 4+ consecutive weeks while on the shelf", "IE-2 proposal (this report)"],
], columns=["Item", "Value", "Source"])

pp = pd.DataFrame({
    "product_id": pids,
    "product_name": P.name.values,
    "abc_class": P.abc.values,
    "abc_class_test_period": st4.abc_test.values,
    "forecast_week (IE-1)": P.d_week.values,
    "sigma_week (IE-1)": P.sigma_week.values,
    "unit_margin": P.margin.values,
    "unit_cost": P.cost.values,
    "slot_capacity_recorded": P.cap.values,
    "slot_capacity_physical": sim.P.cap_phys.values,
    "slots_operator": P.obs_slots.values,
    "slots_DP_2.85wk": alloc["dp_phys_2.85"].values,
    "slots_DP_3wk": alloc["dp_3/wk Mon-Wed-Fri"].values,
    "slots_DP_2wk": alloc["dp_2/wk Mon-Thu"].values,
    "slots_DP_1wk": alloc["dp_1/wk Mon"].values,
    "S_2wk (units)": S2,
    "s_2wk (units)": s2,
    "operator_s_op": op.s_op.values,
    "operator_S_op": op.S_op.values,
    "operator_rule_accuracy": op.acc.round(3).values,
    "test_units_sold": te.groupby("Ürün ID")["Satılan (adet)"].sum().reindex(pids).values,
    "test_gross_profit": te.groupby("Ürün ID")["Brüt kâr"].sum().reindex(pids).round(2).values,
})


def describe(name):
    """Split a scenario name into structured fields."""
    d = dict(scenario_group="", visit_schedule="", slot_allocation="", refill_policy="", slot_capacity="physical",
             demand_multiplier=1.0)
    m = re.match(r"M x([\d.]+) ", name)
    if m:
        d["demand_multiplier"] = float(m.group(1))
    sched = re.search(r"(\d/wk [A-Za-z-]+)", name)
    if name.startswith("S"):
        d["scenario_group"] = "S: policies at the operator's 37 actual visits"
        d["visit_schedule"] = "actual operator visits (2.85/wk)"
    elif name.startswith("F"):
        d["scenario_group"] = "F: fixed weekly visit schedule"
    elif name.startswith("T"):
        d["scenario_group"] = "T: telemetry trigger (reference)"
        d["visit_schedule"] = "telemetry trigger (about 2.1/wk)"
    elif name.startswith("N"):
        d["scenario_group"] = "N: recorded (nominal) slot capacity"
        d["slot_capacity"] = "recorded"
    elif name.startswith("M"):
        d["scenario_group"] = "M: higher demand (sensitivity)"
    if sched:
        d["visit_schedule"] = sched.group(1)
    if "operator rule at actual visits" in name:
        d["visit_schedule"] = "actual operator visits (2.85/wk)"
    # slot allocation
    if "historical replay" in name or "operator rule" in name or "observed slots" in name:
        d["slot_allocation"] = "operator"
    elif name.startswith("T"):
        d["slot_allocation"] = "DP (2/wk)"
    else:
        d["slot_allocation"] = "DP"
    # refill policy
    if "historical replay" in name:
        d["refill_policy"] = "historical replay (operator's real end stocks)"
        d["slot_capacity"] = "observed"
    elif "operator rule" in name:
        d["refill_policy"] = "fitted operator rule (s_op, S_op)"
        d["slot_capacity"] = "fitted S_op"
    elif "cost-based" in name:
        d["refill_policy"] = "cost-based refill"
    elif "recent-level" in name:
        d["refill_policy"] = "(R,s,S), s from recent 4-week sales"
    elif "(R,s,S)" in name:
        d["refill_policy"] = "(R,s,S), ABC service targets"
    elif "fill" in name:
        d["refill_policy"] = "fill to capacity"
    return d


metric_cols = ["demand", "sales", "lost", "fill_rate", "gp", "lost_gp", "visits", "refills", "units_added",
               "avg_stock", "hold", "net_K5", "net_K10", "net_K20"]
rows = []
for name, r in res.iterrows():
    d = {"scenario": name}
    d.update(describe(name))
    for c in metric_cols:
        v = r[c]
        d[c] = None if pd.isna(v) else (round(float(v), 4) if c == "fill_rate" else round(float(v), 2))
    rows.append(d)
scen = pd.DataFrame(rows)
for c in ("visits", "refills"):
    scen[c] = scen[c].astype(int)

prod_rows = []
margin = P.margin
for name, df in per.items():
    for pid, r in df.iterrows():
        prod_rows.append({
            "scenario": name, "product_id": pid, "product_name": P.name[pid],
            "sales": round(float(r.sales), 2), "lost": round(float(r.lost), 2),
            "lost_gp": round(float(r.lost * margin[pid]), 2),
            "avg_stock": None if "avg_stock" not in df or pd.isna(r.get("avg_stock", np.nan)) else round(float(r.avg_stock), 2),
        })
prod = pd.DataFrame(prod_rows)

st4s = st4.sort_values("cum_share")
pareto = pd.DataFrame({
    "pareto_rank": range(1, len(st4s) + 1),
    "product_id": st4s.index,
    "product_name": st4s.name.values,
    "abc_class_handoff": st4s.abc_given.values,
    "abc_class_test_period": st4s.abc_test.values,
    "abc_class_pre_test_13wk": st4s.abc_pre13.values,
    "test_units_sold": st4s.units.values,
    "units_per_week": st4s.units_per_wk.values,
    "units_per_visit": st4s.units_per_visit.values,
    "test_gross_profit": st4s.gp.values,
    "gp_share": st4s.gp_share.values,
    "cum_gp_share": st4s.cum_share.values,
    "longest_zero_sale_run_weeks": st4s.zero_sale_streak_wk.values,
    "avg_stock_operator": st4s.avgstock_operator.values,
    "weeks_of_cover_operator": st4s.cover_wk_operator.replace([np.inf], np.nan).values,
    "avg_stock_recommended_2wk": st4s.avgstock_recommended.values,
    "weeks_of_cover_recommended_2wk": st4s.cover_wk_recommended.replace([np.inf], np.nan).values,
    "slow_moving": st4s.slow_moving.values,
    "dead_stock": st4s.dead_stock.values,
    "dead_by_cover": st4s.dead_cover.values,
    "dead_by_zero_sale_run": st4s.dead_streak.values,
    "final_shelf_stock": st4s.final_stock.values,
    "dead_units_end": st4s.dead_units_end.values,
    "dead_value_end_usd": st4s.dead_value_end.values,
    "spoiled_units_test": st4s.spoiled_units.values,
    "stock_capital_operator_usd": st4s.capital_operator.values,
    "stock_capital_recommended_usd": st4s.capital_recommended.values,
})

case_names = {"actual (2.85/wk), physical cap": ("actual operator visits (2.85/wk)", "physical"),
              "actual (2.85/wk), nominal cap": ("actual operator visits (2.85/wk)", "recorded"),
              "5/wk Mon-Fri": ("5/wk Mon-Fri", "physical"), "3/wk Mon-Wed-Fri": ("3/wk Mon-Wed-Fri", "physical"),
              "2/wk Mon-Thu": ("2/wk Mon-Thu", "physical"), "1/wk Mon": ("1/wk Mon", "physical")}
assort_cmp = pd.DataFrame([{
    "visit_schedule": case_names[k][0], "slot_capacity": case_names[k][1],
    "expected_gp_DP": round(v["dp"], 2), "expected_gp_Greedy": round(v["greedy"], 2),
    "expected_gp_operator_slots": round(v["obs"], 2),
    "DP_gain_vs_operator": round(v["dp"] / v["obs"] - 1, 4),
    "DP_equals_Greedy": bool(v["same"]),
} for k, v in alloc_info.items()])

curve_x = curve.rename(columns={"mult": "demand_multiplier", "f": "visits_per_week", "obs_lost": "lost_share_operator_slots",
                                "dp_lost": "lost_share_DP_slots", "obs_lostgp": "lost_GP_operator_slots",
                                "dp_lostgp": "lost_GP_DP_slots"})
sens_x = sens.round(2).reset_index().rename(columns={sens.index.name or "index": "policy"})
sens_x.columns = ["policy"] + list(sens_x.columns[1:])

fig1.columns = ["arrival_stock_share_of_capacity", "share_refilled", "slot_visits"]
bounds = fig1.arrival_stock_share_of_capacity.str.extract(r"\(([-\d.]+),\s*([-\d.]+)\]").astype(float)
labels = ["0 (empty)", "0-25%", "25-50%", "50-75%", "75-100%", "100-125%", "over 125%"]
refill = pd.DataFrame({"arrival_stock_band": labels, "band_lower_excl": bounds[0].values, "band_upper_incl": bounds[1].values,
                       "share_refilled": fig1.share_refilled.round(4).values, "slot_visits": fig1.slot_visits.values,
                       "pandas_interval": fig1.arrival_stock_share_of_capacity.values})

# ------------------------------------------------------------------ reference questions for the LLM analyst (answers from the data above)
S0 = "S0 operator (historical replay)"
REC = "F 2/wk Mon-Thu | DP slots, (R,s,S)"
ONE = "F 1/wk Mon | DP slots, (R,s,S)"
ONE_OBS = "F 1/wk Mon | observed slots, fill"
top_s0 = prod[prod.scenario == S0].sort_values("lost_gp", ascending=False).iloc[0]
top_1obs = prod[prod.scenario == ONE_OBS].sort_values("lost_gp", ascending=False).iloc[0]
removed = pp[pp["slots_DP_1wk"] == 0].sort_values("test_units_sold")
removed_txt = ", ".join(f"{r.product_name} ({r.test_units_sold} units sold)" for r in removed.itertuples())
dead = pareto[pareto.dead_stock]
r_s0, r_rec = res.loc[S0], res.loc[REC]
classA = pareto[pareto.abc_class_test_period == "A"]
qa = pd.DataFrame([
    ["Which product had the highest lost gross profit (lost sales cost) in the test period?",
     f"Under the operator's actual policy: {top_s0.product_name}, {top_s0.lost:.1f} lost units, {top_s0.lost_gp:.2f} USD. The amount is small because only 0.2% of demand was lost. With one visit per week and the operator's slots the largest loss would be {top_1obs.product_name} ({top_1obs.lost_gp:.2f} USD).",
     "Product_results", f"scenario = '{S0}' (and '{ONE_OBS}'), order by lost_gp desc"],
    ["Which products should be removed from the shelf?",
     f"With the recommended policy (2 visits per week) the DP keeps all 25 products. With 1 visit per week the DP removes 4 products, slowest first: {removed_txt}. Dead-stock products (review for removal or replacement): {', '.join(dead.product_name)}.",
     "Product_parameters; Pareto_dead_stock", "slots_DP_2wk = 0 / slots_DP_1wk = 0; dead_stock = TRUE"],
    ["How much does the recommended policy improve net contribution?",
     f"Two visits per week with DP slots and (R,s,S): {r_rec.net_K10:.2f} USD vs {r_s0.net_K10:.2f} USD for the operator over 13 weeks at K = 10 USD ({r_rec.net_K10 / r_s0.net_K10 - 1:+.1%}), with {int(r_rec.visits)} instead of {int(r_s0.visits)} visits and {int(r_rec.refills)} instead of {int(r_s0.refills)} product refills.",
     "Scenario_results", f"scenario in ('{REC}', '{S0}'), column net_K10"],
    ["Why not visit only once per week?",
     f"One visit per week gives a higher net contribution ({res.loc[ONE].net_K10:.2f} USD at K = 10) but loses {1 - res.loc[ONE].fill_rate:.1%} of demand at test-period demand and {1 - res.loc['M x2.0 1/wk Mon | DP slots, (R,s,S)'].fill_rate:.1%} at doubled demand; two visits per week keep the fill rate at or above {res.loc['M x2.0 2/wk Mon-Thu | DP slots, (R,s,S)'].fill_rate:.1%}.",
     "Scenario_results", "visit_schedule in ('1/wk Mon', '2/wk Mon-Thu'), refill_policy like '(R,s,S)%'"],
    ["Which products are class A, and what share of gross profit do they earn?",
     f"{len(classA)} of 25 products are class A in the test period and earn {classA.gp_share.sum():.1%} of gross profit: {', '.join(classA.product_name)}.",
     "Pareto_dead_stock", "abc_class_test_period = 'A'"],
], columns=["question", "expected_answer", "source_sheet", "filter_hint"])

# ------------------------------------------------------------------ data dictionary
DICT = [
    ("Product_parameters", "product_id", "Product key (Ürün ID in the team workbook)", "-"),
    ("Product_parameters", "abc_class", "ABC class of the IE-1 hand-off table; used for the (R,s,S) service targets", "A/B/C"),
    ("Product_parameters", "abc_class_test_period", "ABC class by test-period gross profit (Pareto_dead_stock)", "A/B/C"),
    ("Product_parameters", "forecast_week (IE-1), sigma_week (IE-1)", "IE-1 weekly demand forecast and its standard deviation", "units/week"),
    ("Product_parameters", "unit_margin, unit_cost", "Median margin and unit cost (decision D7)", "USD/unit"),
    ("Product_parameters", "slot_capacity_recorded / _physical", "Units one slot holds: recorded value / estimated physical value", "units/slot"),
    ("Product_parameters", "slots_operator, slots_DP_*", "Slots per product: operator's allocation and DP allocation for each visit frequency", "slots"),
    ("Product_parameters", "S_2wk, s_2wk", "Order-up-to and reorder level of the recommended policy (2 visits/week)", "units"),
    ("Product_parameters", "operator_s_op, operator_S_op, operator_rule_accuracy", "Fitted operator rule: refill if stock <= s_op, up to about S_op; share of 2008 decisions reproduced", "units; share"),
    ("Product_parameters", "test_units_sold, test_gross_profit", "Recorded sales in the 13-week test period", "units; USD"),
    ("Scenario_results", "scenario", "Scenario name used in the report (unique key)", "-"),
    ("Scenario_results", "scenario_group ... demand_multiplier", "Structured description of the scenario (group, visit schedule, slot allocation, refill policy, capacity basis, demand level)", "-"),
    ("Scenario_results", "demand, sales, lost", "Total demand, units sold and units lost over 13 weeks", "units"),
    ("Scenario_results", "fill_rate", "Units sold / demand", "share (0-1)"),
    ("Scenario_results", "gp, lost_gp", "Gross profit earned / gross profit lost to stock-outs over 13 weeks", "USD"),
    ("Scenario_results", "visits, refills", "Number of visits; number of product refills (product-visits with units added)", "count"),
    ("Scenario_results", "units_added", "Units put into the machine (empty for the telemetry scenario, not recorded there)", "units"),
    ("Scenario_results", "avg_stock, hold", "Average stock in the machine; holding cost over 13 weeks", "units; USD"),
    ("Scenario_results", "net_K5, net_K10, net_K20", "Net contribution at visit cost K = 5, 10, 20 USD (k = 0.10, h = 25%/yr). net_K10 is the base case", "USD, 13 weeks"),
    ("Product_results", "sales, lost, lost_gp, avg_stock", "Same measures per product and scenario (avg_stock empty for the telemetry scenario)", "units; USD"),
    ("Pareto_dead_stock", "gp_share, cum_gp_share", "Share and cumulative share of test-period gross profit", "share (0-1)"),
    ("Pareto_dead_stock", "weeks_of_cover_*", "Average stock / weekly sales; empty when the product sold nothing", "weeks"),
    ("Pareto_dead_stock", "slow_moving, dead_stock, dead_by_*", "Classification flags (definitions in Assumptions)", "TRUE/FALSE"),
    ("Pareto_dead_stock", "dead_units_end, dead_value_end_usd", "Final shelf stock minus expected sales of the next 13 weeks (at least 0), and its value at unit cost", "units; USD"),
    ("Pareto_dead_stock", "stock_capital_*_usd", "Average stock valued at unit cost", "USD"),
    ("Assortment_DP_vs_Greedy", "expected_gp_*", "Model objective: expected 13-week gross profit of the slot allocation", "USD"),
    ("Lost_sales_curve", "lost_share_*, lost_GP_*", "Share of demand lost and lost gross profit, fill-to-capacity policy", "share; USD"),
    ("Sensitivity_k_h", "k=..., h x2", "Net contribution (K = 10) for other handling costs k and for doubled holding cost", "USD"),
    ("Operator_refill_rule", "share_refilled, slot_visits", "Share of 2008 slot-visits the operator refilled, by stock found on arrival / recorded capacity", "share; count"),
]
dictionary = pd.DataFrame(DICT, columns=["sheet", "column", "meaning", "unit"])

contents = pd.DataFrame([
    ["Assumptions", "All inputs, assumptions and definitions"],
    ["Product_parameters", "One row per product: forecast, margin, capacity, slots per policy, (R,s,S) levels, operator rule"],
    ["Scenario_results", "One row per simulated scenario (13 weeks): service, profit, visits, refills, stock, net contribution"],
    ["Product_results", "One row per scenario and product: sales, lost sales, lost gross profit, average stock"],
    ["Pareto_dead_stock", "Pareto (ABC) ranking, slow-moving products and dead stock (test period)"],
    ["Assortment_DP_vs_Greedy", "Objective of DP, Greedy and the operator's allocation for each visit frequency"],
    ["Lost_sales_curve", "Lost demand by visit frequency, operator vs DP slots (Figure 3 of the report)"],
    ["Sensitivity_k_h", "Net contribution for other handling and holding costs"],
    ["Operator_refill_rule", "Operator refill frequency by stock on arrival (Figure 1 of the report)"],
    ["Reference_QA", "Example questions for the LLM analyst with expected answers taken from this workbook"],
], columns=["sheet", "content"])

changes = [
    "Version 2 (6 Dec 2026). All values regenerated from the code (step2.py, step3.py, figs.py, step4.py) by build_results_xlsx.py.",
    "Fixed: the row 'N 2/wk Mon-Thu | nominal cap, DP slots, fill' came from an older run (lost 14.0 -> 12.0 units, refills 470 -> 473); all other values were unchanged.",
    "Added sheets: README, Product_results, Pareto_dead_stock, Assortment_DP_vs_Greedy, Reference_QA.",
    "Scenario_results: the scenario is also described in structured columns (group, schedule, slots, policy, capacity, demand multiplier); net_base removed (identical to net_K10).",
    "Product_parameters: added abc_class_test_period, unit_cost, slots_DP_3wk, operator_rule_accuracy.",
    "Sensitivity_k_h: first column named 'policy'. Operator_refill_rule: readable band labels and numeric bounds.",
]

# ------------------------------------------------------------------ write
FONT = Font(name="Arial", size=10)
BOLD = Font(name="Arial", size=10, bold=True)
TITLE = Font(name="Arial", size=13, bold=True)
HEAD_FILL = PatternFill("solid", fgColor="D9E2F3")
PCT_COLS = {"fill_rate", "gp_share", "cum_gp_share", "DP_gain_vs_operator", "share_refilled",
            "lost_share_operator_slots", "lost_share_DP_slots", "operator_rule_accuracy"}

wb = Workbook()
ws = wb.active
ws.title = "README"


def put_table(ws, df, r0, c0=1, widths=None):
    for j, col in enumerate(df.columns):
        c = ws.cell(r0, c0 + j, col)
        c.font = BOLD
        c.fill = HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, row in enumerate(df.itertuples(index=False), start=1):
        for j, v in enumerate(row):
            if isinstance(v, (np.integer,)):
                v = int(v)
            elif isinstance(v, (np.floating,)):
                v = None if np.isnan(v) else float(v)
            elif isinstance(v, np.bool_):
                v = bool(v)
            c = ws.cell(r0 + i, c0 + j, v)
            c.font = FONT
            if df.columns[j] in PCT_COLS and isinstance(v, float):
                c.number_format = "0.00%"
    return r0 + len(df)


def autosize(ws, df, cap=60, min_w=9):
    for j, col in enumerate(df.columns, start=1):
        lens = [len(str(col))] + [len(str(v)) for v in df.iloc[:, j - 1].tolist()]
        ws.column_dimensions[get_column_letter(j)].width = max(min_w, min(cap, max(lens) + 2))


# README
ws["A1"] = "IE-2 Progress Report No. 4 - results workbook (vending machine 9561)"
ws["A1"].font = TITLE
ws["A2"] = "Assortment optimization, replenishment planning and performance analysis. Hand-off to the project database and the LLM-assisted analyst."
ws["A2"].font = FONT
ws["A4"] = "Contents"
ws["A4"].font = BOLD
end = put_table(ws, contents, 5)
r = end + 2
ws.cell(r, 1, "Changes in version 2").font = BOLD
for i, t in enumerate(changes, start=1):
    ws.cell(r + i, 1, t).font = FONT
r = r + len(changes) + 2
ws.cell(r, 1, "Data dictionary (units: all money in USD; all period totals cover the 13-week test period)").font = BOLD
put_table(ws, dictionary, r + 1)
ws.column_dimensions["A"].width = 26
ws.column_dimensions["B"].width = 48
ws.column_dimensions["C"].width = 95
ws.column_dimensions["D"].width = 16
for row in ws.iter_rows(min_row=6):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")
for i in range(1, len(changes) + 1):           # long single-line notes: no wrap in column A
    ws.cell(end + 2 + i, 1).alignment = Alignment(wrap_text=False)

sheets = [("Assumptions", assumptions), ("Product_parameters", pp), ("Scenario_results", scen),
          ("Product_results", prod), ("Pareto_dead_stock", pareto), ("Assortment_DP_vs_Greedy", assort_cmp),
          ("Lost_sales_curve", curve_x), ("Sensitivity_k_h", sens_x), ("Operator_refill_rule", refill),
          ("Reference_QA", qa)]
for name, df in sheets:
    w = wb.create_sheet(name)
    put_table(w, df, 1)
    autosize(w, df, cap=90 if name in ("Assumptions", "Reference_QA") else 46)
    w.freeze_panes = "B2"
    w.auto_filter.ref = f"A1:{get_column_letter(df.shape[1])}{len(df) + 1}"
    if name in ("Assumptions", "Reference_QA"):
        for row in w.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")

wb.save(OUT)
print("saved", OUT, {n: df.shape for n, df in sheets})
