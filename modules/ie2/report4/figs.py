from sim import *
import sim, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
res = pd.read_pickle("results.pkl")
CAPP = P.cap_phys.values; OBS = P.obs_slots.values
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})

def dp_alloc(v, cap, mult=1.0):
    Vt = value_table(v, pd.Series(cap, index=pids), tb=1e-4, mult=mult); return dp(Vt, C_SLOTS)[1]

# --- extra runs: lost-sales share by visit frequency, observed vs DP slots, fill policy, demand x1 and x2
sched = {1: [0], 2: [0, 3], 3: [0, 2, 4], 5: [0, 1, 2, 3, 4]}
curve = []
for mult in (1.0, 2.0):
    sim.MULT = mult
    for f, wd in sched.items():
        tv = schedule(wd); v = len(tv) / 13
        kd = dp_alloc(v, CAPP, mult)
        ro = simulate(OBS, CAPP, tv, "fill", init=(OBS * CAPP).astype(float))
        rd = simulate(kd, CAPP, tv, "fill", init=(kd * CAPP).astype(float))
        curve.append(dict(mult=mult, f=f, obs_lost=1 - ro["fill_rate"], dp_lost=1 - rd["fill_rate"],
                          obs_lostgp=ro["lost_gp"], dp_lostgp=rd["lost_gp"]))
sim.MULT = 1.0
curve = pd.DataFrame(curve); print(curve.round(4)); curve.to_csv("curve.csv", index=False)

# --- Figure 1: operator refill probability vs arrival stock / recorded capacity (2008, before test)
d = s[(s.ts >= "2008-01-01") & (s.ts < TEST0) & (s["Slotta ürün değişti (1/0)"] == 0)].copy()
d["rel"] = d["Varış stoku"] / d["Slot kapasitesi"]; d["ref"] = d["Eklenen"] > 0
bins = [-0.01, 0, 0.25, 0.5, 0.75, 1.0, 1.25, 3]
labs = ["0\n(empty)", "0–25%", "25–50%", "50–75%", "75–100%", "100–125%", ">125%"]
g = d.groupby(pd.cut(d.rel, bins), observed=False).ref.agg(["mean", "size"])
fig, ax = plt.subplots(figsize=(6.3, 2.9), dpi=200)
b = ax.bar(range(len(g)), g["mean"] * 100, color=BLUE, width=0.62)
for i, (m, n) in enumerate(zip(g["mean"], g["size"])):
    ax.text(i, m * 100 + 2, f"{m*100:.0f}%", ha="center", va="bottom", color=INK, fontsize=8)
ax.set_xticks(range(len(g))); ax.set_xticklabels(labs, fontsize=8)
ax.set_ylim(0, 112); ax.set_ylabel("Slot-visits refilled (%)")
ax.set_xlabel("Stock found on arrival, as share of recorded slot capacity")
ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig("fig1_operator_rule.png"); plt.close(fig)
g.to_csv("fig1_data.csv")

# --- Figure 2: lost sales vs visit frequency (two panels: test-period demand, doubled demand)
fig, axs = plt.subplots(1, 2, figsize=(6.3, 2.8), dpi=200, sharey=True)
for ax, mult, ttl in zip(axs, (1.0, 2.0), ("Test-period demand", "Demand × 2 (high-season test)")):
    c = curve[curve.mult == mult]
    ax.plot(c.f, c.obs_lost * 100, color=ORANGE, lw=2, marker="o", ms=5, label="Operator's slot allocation")
    ax.plot(c.f, c.dp_lost * 100, color=BLUE, lw=2, marker="o", ms=5, label="DP slot allocation")
    ax.set_title(ttl, fontsize=9, color=INK); ax.set_xticks([1, 2, 3, 5]); ax.set_xlabel("Visits per week")
    ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    last = c[c.f == 1].iloc[0]
    ax.annotate(f"{last.obs_lost*100:.1f}%", (1, last.obs_lost * 100), xytext=(6, 0), textcoords="offset points", fontsize=8, color=INK, va="center")
    ax.annotate(f"{last.dp_lost*100:.1f}%", (1, last.dp_lost * 100), xytext=(8, -9), textcoords="offset points", fontsize=8, color=INK, va="top")
axs[0].set_ylabel("Demand lost (%)")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 1.02))
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig("fig2_lost_sales.png"); plt.close(fig)

# --- Figure 3: net contribution by policy (K = 10)
items = [("Operator\n(actual, 2.8/wk)", "S0 operator (historical replay)"),
         ("DP + (R,s,S)\n5/wk", "F 5/wk Mon-Fri | DP slots, (R,s,S)"),
         ("DP + (R,s,S)\n3/wk", "F 3/wk Mon-Wed-Fri | DP slots, (R,s,S)"),
         ("Telemetry trigger\n(fill, 2.1/wk)", "T telemetry trigger, DP slots, fill"),
         ("DP + (R,s,S)\n2/wk", "F 2/wk Mon-Thu | DP slots, (R,s,S)"),
         ("DP + (R,s,S)\n1/wk", "F 1/wk Mon | DP slots, (R,s,S)")]
vals = [res.loc[k, "net_K10"] for _, k in items]
fig, ax = plt.subplots(figsize=(6.3, 2.9), dpi=200)
cols = [ORANGE] + [BLUE] * (len(items) - 1)
ax.bar(range(len(items)), vals, color=cols, width=0.62)
for i, v in enumerate(vals): ax.text(i, v + 15, f"{v:,.0f}", ha="center", va="bottom", fontsize=8, color=INK)
ax.axhline(vals[0], color=INK2, lw=0.8, ls="--")
ax.set_xticks(range(len(items))); ax.set_xticklabels([a for a, _ in items], fontsize=7.5)
ax.set_ylabel("Net contribution, 13 weeks (USD)"); ax.set_ylim(0, max(vals) * 1.15)
ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig("fig3_net.png"); plt.close(fig)

# --- k and h sensitivity for key policies
keys = {"Operator (actual)": "S0 operator (historical replay)", "DP+(R,s,S) 3/wk": "F 3/wk Mon-Wed-Fri | DP slots, (R,s,S)",
        "DP+(R,s,S) 2/wk": "F 2/wk Mon-Thu | DP slots, (R,s,S)", "DP+(R,s,S) 1/wk": "F 1/wk Mon | DP slots, (R,s,S)"}
sens = {}
for nm, k_ in keys.items():
    r_ = res.loc[k_]
    sens[nm] = {f"k={kk}": r_.gp - 10 * r_.visits - kk * r_.refills - r_.hold for kk in (0.05, 0.10, 0.20)}
    sens[nm]["h x2"] = r_.gp - 10 * r_.visits - 0.1 * r_.refills - 2 * r_.hold
print(pd.DataFrame(sens).T.round(1)); pd.DataFrame(sens).T.to_csv("sens_kh.csv")
