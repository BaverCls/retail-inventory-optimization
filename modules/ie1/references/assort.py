import warnings, sys, json
import numpy as np, pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from scipy.stats import norm
warnings.simplefilter("ignore")

F = sys.argv[1]
H = 13; KMAX = 5
w = pd.read_excel(F, "Haftalık_Satış")
w.columns = ["week", "pid", "units", "rev", "gp", "spoiled", "slotvisits", "empty", "slots", "cap", "price"]
w["week"] = pd.to_datetime(w["week"])
weeks = sorted(w.week.unique()); T = len(weeks)
test0 = weeks[T - H]
s = pd.read_excel(F, "Slot_Ziyaret"); s["ts"] = pd.to_datetime(s["Ziyaret zamanı"])
s.columns = [c for c in s.columns]
abc = pd.read_excel(F, "ABC_Analizi", header=5)[["Ürün ID", "Ürün adı", "ABC sınıfı"]].dropna()
abc.columns = ["pid", "name", "abc"]; abc["pid"] = abc.pid.astype(int)

pre = s[(s.ts < test0) & (s.ts >= test0 - pd.Timedelta(weeks=8))]
te = s[s.ts >= test0]
v_plan = pre["Ziyaret ID"].nunique() / 8
v_test = te["Ziyaret ID"].nunique() / H
lastv = pre[pre.ts == pre.ts.max()]
C = len(lastv)  # slots in machine
obs_slots = lastv.groupby("Ürün ID").size()
cands = sorted(obs_slots.index)

rows = []
for p in cands:
    ser = w[(w.pid == p) & (w.week < test0)].set_index("week").units
    # contiguous recent segment
    idx = [weeks.index(x) for x in ser.index]
    seg = []
    for i in reversed(range(len(idx))):
        if i < len(idx) - 1 and idx[i + 1] - idx[i] != 1: break
        seg.append(ser.iloc[i])
    y = np.array(seg[::-1], float)
    seasonal = len(y) >= 104
    if seasonal:
        m = ExponentialSmoothing(y, trend="add", damped_trend=True, seasonal="add", seasonal_periods=52,
                                 initialization_method="estimated").fit()
    else:
        m = ExponentialSmoothing(y, trend="add", damped_trend=True, initialization_method="estimated").fit()
    fc = np.maximum(m.forecast(H), 0)
    sig = float(np.std(m.resid[-52:]))
    pp = pre[pre["Ürün ID"] == p]
    rows.append(dict(pid=p, n_hist=len(y), model="Seasonal HW" if seasonal else "Damped Holt",
                     d_week=fc.mean(), d_naive4=y[-4:].mean(), sigma_week=sig,
                     cap=pp["Slot kapasitesi"].median(), price=pp["Birim fiyat"].median(),
                     cost=pp["Birim maliyet"].median(), obs_slots=int(obs_slots[p])))
P = pd.DataFrame(rows).merge(abc, on="pid", how="left")
P["margin"] = P.price - P.cost

def exp_sales_cycle(mu, sd, Q):
    # E[min(D+, Q)], D ~ Normal(mu, sd), numerically
    sd = max(sd, np.sqrt(max(mu, 1e-6)))
    x = np.linspace(0, max(Q, 0), 400)
    if Q <= 0: return 0.0
    # E[min(D+,Q)] = integral_0^Q P(D > x) dx
    return float(np.trapezoid(1 - norm.cdf(x, mu, sd), x))

def value_table(P, v, dcol="d_week", fixed=0.0):
    V = np.zeros((len(P), KMAX + 1))
    for i, r in P.reset_index(drop=True).iterrows():
        mu = r[dcol] / v; sd = r.sigma_week / np.sqrt(v)
        for k in range(1, KMAX + 1):
            V[i, k] = H * v * exp_sales_cycle(mu, sd, k * r.cap) * r.margin - fixed * H
    return V

def dp(V, C):
    n = V.shape[0]
    best = np.full((n + 1, C + 1), -1e18); best[0, :] = 0
    choice = np.zeros((n + 1, C + 1), int)
    for i in range(1, n + 1):
        for c in range(C + 1):
            for k in range(0, min(KMAX, c) + 1):
                val = best[i - 1, c - k] + V[i - 1, k]
                if val > best[i, c]: best[i, c] = val; choice[i, c] = k
    ks = []; c = C
    for i in range(n, 0, -1):
        k = choice[i, c]; ks.append(k); c -= k
    return best[n, C], np.array(ks[::-1])

def greedy(V, C):
    n = V.shape[0]; k = np.zeros(n, int); used = 0
    while used < C:
        gains = np.array([V[i, k[i] + 1] - V[i, k[i]] if k[i] < KMAX else -1e18 for i in range(n)])
        i = gains.argmax()
        if gains[i] <= 0: break
        k[i] += 1; used += 1
    return sum(V[i, k[i]] for i in range(n)), k

def evaluate(V, ks):
    return sum(V[i, ks[i]] for i in range(len(ks)))

out = {}
scen = {
    "base (ETS demand, planned visits 4.4/wk)": dict(v=v_plan, dcol="d_week", fixed=0.0),
    "fixed product cost 0.50/wk": dict(v=v_plan, dcol="d_week", fixed=0.5),
    "actual test visits 2.8/wk": dict(v=v_test, dcol="d_week", fixed=0.0),
    "naive 4-wk demand": dict(v=v_plan, dcol="d_naive4", fixed=0.0),
}
alloc = {}
for name, sc in scen.items():
    V = value_table(P, sc["v"], sc["dcol"], sc["fixed"])
    vd, kd = dp(V, C)
    vg, kg = greedy(V, C)
    vo = evaluate(V, P.obs_slots.values)
    out[name] = dict(obs=vo, dp=vd, greedy=vg, gap=(vd - vg) / vd, uplift=(vd - vo) / vo,
                     dp_products=int((kd > 0).sum()), greedy_products=int((kg > 0).sum()),
                     dp_slots=int(kd.sum()), greedy_slots=int(kg.sum()), same=bool((kd == kg).all()))
    alloc[name] = (kd, kg)
print(f"C={C} v_plan={v_plan:.2f} v_test={v_test:.2f}")
print(pd.DataFrame(out).T.to_string())
kd, kg = alloc["base (ETS demand, planned visits 4.4/wk)"]
P["dp_slots"] = kd; P["greedy_slots"] = kg
kf, _ = alloc["fixed product cost 0.50/wk"]; P["dp_slots_fixed"] = kf
kv, _ = alloc["actual test visits 2.8/wk"]; P["dp_slots_v28"] = kv
V0 = value_table(P, v_plan)
P["exp_gp_obs"] = [V0[i, k] for i, k in enumerate(P.obs_slots)]
P["exp_gp_dp"] = [V0[i, k] for i, k in enumerate(kd)]
# realized test-period performance (baseline)
rt = te.groupby("Ürün ID").agg(units=("Satılan (adet)", "sum"), gp=("Brüt kâr", "sum"), rev=("Ciro", "sum"),
                               empty=("Varışta boş (1/0)", "mean"))
P = P.merge(rt, left_on="pid", right_index=True, how="left")
P.to_csv("assort.csv", index=False)
print(P[["pid", "name", "abc", "model", "d_week", "sigma_week", "cap", "margin", "obs_slots", "dp_slots", "dp_slots_fixed", "dp_slots_v28", "exp_gp_obs", "exp_gp_dp", "gp", "empty"]].round(2).sort_values("d_week", ascending=False).to_string())
base = dict(visits=int(te["Ziyaret ID"].nunique()), units=int(te["Satılan (adet)"].sum()),
            rev=float(te["Ciro"].sum()), gp=float(te["Brüt kâr"].sum()),
            empty=float(te["Varışta boş (1/0)"].mean()), products=int(te["Ürün ID"].nunique()),
            slots=C, v_plan=v_plan, v_test=v_test)
empty_abc = te.merge(abc, left_on="Ürün ID", right_on="pid").groupby("abc")["Varışta boş (1/0)"].mean()
base["empty_abc"] = empty_abc.to_dict()
# pre-test 13 weeks for comparison
pr13 = s[(s.ts < test0) & (s.ts >= test0 - pd.Timedelta(weeks=13))]
base["pre13"] = dict(visits=int(pr13["Ziyaret ID"].nunique()), units=int(pr13["Satılan (adet)"].sum()),
                     gp=float(pr13["Brüt kâr"].sum()), empty=float(pr13["Varışta boş (1/0)"].mean()))
print(json.dumps(base, indent=1, default=float))
json.dump(dict(base=base, scen=out), open("assort.json", "w"), indent=1, default=float)
