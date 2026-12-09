"""IE-2 Report 4 - step 4: Pareto (ABC), slow-moving products and dead stock.

Run after step3.py (same folder, same inputs). Writes step4_products.csv, step4_summary.json, fig4_pareto.png.

All thresholds below are IE-2 proposals, kept as parameters so the team can change them:
  Pareto / ABC : products ranked by test-period gross profit; class A up to 80 % cumulative share,
                 B up to 95 %, C the rest (same thresholds as the ABC_Analizi sheet of the workbook).
  Slow-moving  : sells less than one unit per refill visit on average in the test period
                 (units sold / operator visits < SLOW_PER_VISIT).
  Dead stock   : (a) stock on the shelf would not sell out within the 13-week planning horizon at the
                 test-period sales rate (weeks of cover > DEAD_COVER_WEEKS), or
                 (b) the product sold nothing for DEAD_STREAK_WEEKS or more consecutive weeks while on the shelf.
                 Dead-stock units = final shelf stock - expected sales in the next 13 weeks (floored at 0),
                 valued at unit cost. Spoiled units ("Bozulan") are reported as realised dead stock.
"""
import json
import matplotlib
from sim import *

matplotlib.use("Agg")
import matplotlib.pyplot as plt

A_CUT, B_CUT = 0.80, 0.95
SLOW_PER_VISIT = 1.0
DEAD_COVER_WEEKS = H_WEEKS
DEAD_STREAK_WEEKS = 4

# ------------------------------------------------------------------ observed test-period data
te = s[(s.ts >= TEST0) & s["Ürün ID"].isin(pids)].copy()
te["week"] = te.ts.dt.normalize() - pd.to_timedelta(te.ts.dt.day_of_week, unit="D")
n_vis = len(test_visits)
weeks = sorted(te.week.unique())
n_weeks = len(weeks)

obs = te.groupby("Ürün ID").agg(units=("Satılan (adet)", "sum"), revenue=("Ciro", "sum"),
                                gp=("Brüt kâr", "sum"), spoiled=("Bozulan", "sum")).reindex(pids).fillna(0)

# pre-test window of the same length, to show how stable the classes are
pre13 = s[(s.ts >= TEST0 - pd.Timedelta(weeks=H_WEEKS)) & (s.ts < TEST0) & s["Ürün ID"].isin(pids)]
gp_pre = pre13.groupby("Ürün ID")["Brüt kâr"].sum().reindex(pids).fillna(0)


def pareto(values):
    v = values.sort_values(ascending=False)
    share = v / v.sum()
    cum = share.cumsum()
    prev = cum - share                       # a product is A if the cumulative share before it is < A_CUT
    cls = np.where(prev < A_CUT, "A", np.where(prev < B_CUT, "B", "C"))
    return pd.DataFrame({"share": share, "cum_share": cum, "cls": cls}, index=v.index)


par = pareto(obs.gp)
par_pre = pareto(gp_pre)

# ------------------------------------------------------------------ slow movers and zero-sale streaks
weekly = te.groupby(["week", "Ürün ID"])["Satılan (adet)"].sum().unstack().reindex(columns=pids)
# NaN = product not on the shelf that week; 0 = on the shelf but no sale
streak = {}
for p in pids:
    best = cur = 0
    for w in weeks:
        x = weekly.loc[w, p] if w in weekly.index else np.nan
        cur = cur + 1 if x == 0 else 0
        best = max(best, cur)
    streak[p] = best

# ------------------------------------------------------------------ stock held: operator vs recommended policy
hist = simulate(P.obs_slots.values, P.cap.values, list(TT[1:]), "fill", hist=True)
tv2 = schedule([0, 3]); v2 = len(tv2) / 13
Vt = value_table(v2, P.cap_phys, tb=1e-4)
_, kd2 = dp(Vt, C_SLOTS)
S2 = kd2 * P.cap_phys.values
rec = simulate(kd2, P.cap_phys.values, tv2, "sS", s_lvl=reorder_levels(7 / 2, S=S2), init=S2.astype(float))

rate_wk = obs.units / n_weeks
final_stock = END.loc[visits[-1]].astype(float)


def cover(avg_stock):
    return np.where(rate_wk > 0, avg_stock / rate_wk.replace(0, np.nan), np.inf)


T = pd.DataFrame({
    "name": P.name, "abc_given": P.abc,
    "units": obs.units, "units_per_wk": rate_wk.round(2), "units_per_visit": (obs.units / n_vis).round(2),
    "gp": obs.gp.round(2), "gp_share": par.share.reindex(pids).round(4), "cum_share": par.cum_share.reindex(pids).round(4),
    "abc_test": par.cls.reindex(pids), "abc_pre13": par_pre.cls.reindex(pids),
    "zero_sale_streak_wk": pd.Series(streak),
    "avgstock_operator": hist["per_prod"].avg_stock.round(1), "cover_wk_operator": cover(hist["per_prod"].avg_stock),
    "avgstock_recommended": rec["per_prod"].avg_stock.round(1), "cover_wk_recommended": cover(rec["per_prod"].avg_stock),
    "slots_recommended": kd2, "final_stock": final_stock,
    "spoiled_units": obs.spoiled, "unit_cost": P.cost,
})
T["slow_moving"] = T.units_per_visit < SLOW_PER_VISIT
T["dead_cover"] = T.cover_wk_operator > DEAD_COVER_WEEKS
T["dead_streak"] = T.zero_sale_streak_wk >= DEAD_STREAK_WEEKS
T["dead_stock"] = T.dead_cover | T.dead_streak
T["dead_units_end"] = np.maximum(T.final_stock - rate_wk * H_WEEKS, 0).round(1)
T["dead_value_end"] = (T.dead_units_end * T.unit_cost).round(2)
T["spoiled_value"] = (T.spoiled_units * T.unit_cost).round(2)
T["capital_operator"] = (T.avgstock_operator * T.unit_cost).round(2)
T["capital_recommended"] = (T.avgstock_recommended * T.unit_cost).round(2)
T = T.loc[par.index]                         # Pareto order
for c in ("cover_wk_operator", "cover_wk_recommended"):
    T[c] = T[c].astype(float).round(1)

# ------------------------------------------------------------------ summary
nA = int((T.abc_test == "A").sum())
slow = T[T.slow_moving]
dead = T[T.dead_stock]
summary = {
    "test_period": f"{TEST0.date()} .. {visits[-1].date()} ({n_weeks} weeks, {n_vis} operator visits)",
    "parameters": dict(A_CUT=A_CUT, B_CUT=B_CUT, SLOW_PER_VISIT=SLOW_PER_VISIT,
                       DEAD_COVER_WEEKS=DEAD_COVER_WEEKS, DEAD_STREAK_WEEKS=DEAD_STREAK_WEEKS),
    "pareto": {
        "products": len(T), "class_A": nA, "class_B": int((T.abc_test == "B").sum()), "class_C": int((T.abc_test == "C").sum()),
        "class_A_share_of_products": round(nA / len(T), 3),
        "class_A_share_of_gp": round(float(T[T.abc_test == "A"].gp.sum() / T.gp.sum()), 3),
        "top5_share_of_gp": round(float(T.gp.head(5).sum() / T.gp.sum()), 3),
        "class_changed_vs_given_abc": T.index[T.abc_test != T.abc_given].tolist(),
        "class_changed_vs_pre13": T.index[T.abc_test != T.abc_pre13].tolist(),
    },
    "slow_moving": {
        "products": slow.name.tolist(),
        "share_of_slots_operator": round(float(P.obs_slots.loc[slow.index].sum() / C_SLOTS), 3),
        "share_of_gp": round(float(slow.gp.sum() / T.gp.sum()), 3),
        "share_of_stock_capital_operator": round(float(slow.capital_operator.sum() / T.capital_operator.sum()), 3),
    },
    "dead_stock": {
        "products": dead.name.tolist(),
        "by_cover": T.name[T.dead_cover].tolist(), "by_streak": T.name[T.dead_streak].tolist(),
        "units_end": float(T.dead_units_end.sum()), "value_end_usd": round(float(T.dead_value_end.sum()), 2),
        "spoiled_units_test": float(T.spoiled_units.sum()), "spoiled_value_test_usd": round(float(T.spoiled_value.sum()), 2),
    },
    "stock_capital_usd": {
        "operator": round(float(T.capital_operator.sum()), 2),
        "recommended_2wk_DP_RsS": round(float(T.capital_recommended.sum()), 2),
        "slow_movers_operator": round(float(slow.capital_operator.sum()), 2),
        "slow_movers_recommended": round(float(slow.capital_recommended.sum()), 2),
    },
}

T.to_csv("step4_products.csv")
json.dump(summary, open("step4_summary.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)

# ---------------------------------------------------------------- short, readable output
pd.set_option("display.width", 120)


def header(t):
    print("\n" + "=" * 70 + f"\n {t}\n" + "=" * 70)


pa, sm, ds, sc = summary["pareto"], summary["slow_moving"], summary["dead_stock"], summary["stock_capital_usd"]

header("PARETO (ABC) - ranked by test-period gross profit")
print(f"A: {pa['class_A']} products   B: {pa['class_B']} products   C: {pa['class_C']} products")
print(f"Class A = {pa['class_A_share_of_products']*100:.0f}% of products, {pa['class_A_share_of_gp']*100:.1f}% of gross profit")
print(f"Top 5 products = {pa['top5_share_of_gp']*100:.1f}% of gross profit")
print(f"Products whose class differs from the long-run ABC used in the report: {len(pa['class_changed_vs_given_abc'])}")

header("SLOW-MOVING AND DEAD-STOCK PRODUCTS")
k = T[T.slow_moving | T.dead_stock][["name", "abc_test", "units", "units_per_visit", "zero_sale_streak_wk",
                                     "cover_wk_operator", "slow_moving", "dead_stock", "dead_units_end"]].copy()
k["slow_moving"] = k.slow_moving.map({True: "yes", False: "-"})
k["dead_stock"] = k.dead_stock.map({True: "yes", False: "-"})
k.columns = ["Product", "ABC", "Units", "Units/visit", "Zero-sale wk", "Cover wk", "Slow", "Dead", "Dead units"]
print(k.to_string(index=False))

header("SUMMARY")
print(f"Slow movers : {len(sm['products'])} products | {sm['share_of_slots_operator']*100:.1f}% of slots | "
      f"{sm['share_of_gp']*100:.1f}% of gross profit | {sm['share_of_stock_capital_operator']*100:.1f}% of stock value")
print(f"Dead stock  : {len(ds['products'])} products | {ds['units_end']:.0f} units at period end | {ds['value_end_usd']:.2f} USD"
      f" | spoiled {ds['spoiled_units_test']:.0f} units")
print(f"Stock value : operator {sc['operator']:.2f} USD, recommended (2/wk) {sc['recommended_2wk_DP_RsS']:.2f} USD | "
      f"slow movers {sc['slow_movers_operator']:.2f} -> {sc['slow_movers_recommended']:.2f} USD")
print("\nDetails saved to step4_products.csv and step4_summary.json; chart saved to fig4_pareto.png.\n")

# ------------------------------------------------------------------ Figure 4: Pareto curve
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(6.3, 3.0), dpi=200)
x = np.arange(1, len(T) + 1)
col = [BLUE if c == "A" else ("#7fb2ea" if c == "B" else "#c9ddf5") for c in T.abc_test]
ax.bar(x, T.gp_share * 100, color=col, width=0.7)
for i, (sm, dd) in enumerate(zip(T.slow_moving, T.dead_stock)):
    if sm or dd:
        ax.text(x[i], T.gp_share.iloc[i] * 100 + 0.6, "D" if dd else "S", ha="center", fontsize=7, color=ORANGE)
ax.set_ylabel("Share of gross profit (%)"); ax.set_xlabel("Products ranked by test-period gross profit")
ax.set_xticks(x); ax.set_xticklabels(x, fontsize=6.5)
ax2 = ax.twinx(); ax2.plot(x, T.cum_share * 100, color=ORANGE, lw=1.8, marker="o", ms=2.5)
ax2.axhline(A_CUT * 100, color=INK2, lw=0.7, ls="--"); ax2.axhline(B_CUT * 100, color=INK2, lw=0.7, ls=":")
ax2.set_ylim(0, 105); ax2.set_ylabel("Cumulative share (%)"); ax2.spines["top"].set_visible(False)
ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.set_title("Bars: A dark, B mid, C light.  S = slow-moving, D = dead stock", fontsize=8, color=INK2)
fig.tight_layout(); fig.savefig("fig4_pareto.png"); plt.close(fig)