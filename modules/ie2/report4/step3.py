from sim import *
import json, pickle

OP = pd.read_csv("op_rule.csv", index_col=0).loc[pids]
CAPP = P.cap_phys.values
OBS = P.obs_slots.values
res = {}
PER = {}   # per-product results of every scenario (sales, lost, avg_stock)


def row(name, r, alloc=None, extra=None):
    d = {k: v for k, v in r.items() if k != "per_prod"}
    d["net_base"] = net(r)
    for K in (5, 10, 20):
        d[f"net_K{K}"] = net(r, K=K)
    if alloc is not None: d["alloc"] = list(map(int, alloc))
    if extra: d.update(extra)
    res[name] = d
    PER[name] = r["per_prod"]
    return d


def dp_alloc(v, cap, dcol="d_week", mult=1.0):
    capS = pd.Series(cap, index=pids)
    V = value_table(v, capS, dcol, mult=mult)
    Vt = value_table(v, capS, dcol, tb=1e-4, mult=mult)
    _, kd = dp(Vt, C_SLOTS); _, kg = greedy(Vt, C_SLOTS)
    vd = sum(V[i, k] for i, k in enumerate(kd)); vg = sum(V[i, k] for i, k in enumerate(kg))
    vo = sum(V[i, k] for i, k in enumerate(OBS))
    return kd, dict(dp=vd, greedy=vg, obs=vo, same=bool((kd == kg).all()))


def trigger_sim(slots, capslot, s_trig, maxgap=7.0, policy="fill", s_lvl=None):
    """telemetry: check every weekday 06:00; visit if any product <= trigger or maxgap days since last visit"""
    checks = schedule([0, 1, 2, 3, 4])
    S = slots * capslot
    x = S.astype(float).copy()
    n = len(pids); sales = np.zeros(n); lost = np.zeros(n); inv = np.zeros(n)
    refills = 0; nvis = 0; last = 0.0; prev_t = 0.0; prevD = cumdem(0.0)
    for t in checks + [HOR]:
        D = cumdem(t); d = D - prevD; prevD = D
        sl = np.minimum(x, d); inv += np.array([avg_stock(x[i], d[i]) for i in range(n)]) * (t - prev_t)
        sales += sl; lost += d - sl; x -= sl; prev_t = t
        if t >= HOR: break
        if (x <= s_trig).any() or (t - last) >= maxgap - 1e-9:
            nvis += 1; last = t
            newx = np.where(x < S, S, x) if policy == "fill" else np.where(x <= s_lvl, np.maximum(S, x), x)
            refills += int((newx > x).sum()); x = newx
    m = P.margin.values
    return dict(demand=float((sales + lost).sum()), sales=float(sales.sum()), lost=float(lost.sum()),
                fill_rate=float(sales.sum() / (sales + lost).sum()), gp=float((sales * m).sum()),
                lost_gp=float((lost * m).sum()), visits=nvis, refills=refills, units_added=np.nan,
                avg_stock=float(inv.sum() / HOR), hold=float((inv * P.cost.values).sum() * H_RATE),
                per_prod=pd.DataFrame({"sales": sales, "lost": lost}, index=pids))


tv_actual = list(TT[1:])
# ---------------- baseline & validation
row("S0 operator (historical replay)", simulate(OBS, P.cap.values, tv_actual, "fill", hist=True), OBS)
row("S0m operator rule (model)", simulate(np.ones(len(pids)), OP.S_op.values, tv_actual, "op", s_lvl=OP.s_op.values), OBS)

# ---------------- knapsack with physical capacity
v_act = len(tv_actual) / 13
alloc_info = {}
kd_act, info = dp_alloc(v_act, CAPP); alloc_info["actual (2.85/wk), physical cap"] = info
kd_nom, info = dp_alloc(v_act, P.cap.values); alloc_info["actual (2.85/wk), nominal cap"] = info

# ---------------- policies at the operator's actual visit times (Mon/Wed/Fri)
R_act = 7 / v_act
S_dp = kd_act * CAPP
s_abc = reorder_levels(R_act, S=S_dp)
row("S1 DP slots + fill to capacity", simulate(kd_act, CAPP, tv_actual, "fill", init=S_dp.astype(float)), kd_act)
row("S2 DP slots + (R,s,S) ABC service", simulate(kd_act, CAPP, tv_actual, "sS", s_lvl=s_abc, init=S_dp.astype(float)), kd_act)
cost_par = dict(R=R_act, d=P.d_week.values / 7, sd=P.sigma_week.values / np.sqrt(7), m=P.margin.values)
row("S2c DP slots + cost-based refill", simulate(kd_act, CAPP, tv_actual, "cost", s_lvl=cost_par, init=S_dp.astype(float)), kd_act)
# forecast-input sensitivity for s levels
s_naive = reorder_levels(R_act, dcol="d_naive4", S=S_dp)
row("S2n (R,s,S) with recent-level demand", simulate(kd_act, CAPP, tv_actual, "sS", s_lvl=s_naive, init=S_dp.astype(float)), kd_act)

# ---------------- visit frequency (fixed weekly cycles)
sched = {"5/wk Mon-Fri": [0, 1, 2, 3, 4], "3/wk Mon-Wed-Fri": [0, 2, 4], "2/wk Mon-Thu": [0, 3], "1/wk Mon": [0]}
freq = {}
for nm, wd in sched.items():
    tv = schedule(wd); v = len(tv) / 13; R = 7 / len(wd)
    kd, info = dp_alloc(v, CAPP); alloc_info[nm] = info
    S_ = kd * CAPP
    r_obs = simulate(OBS, CAPP, tv, "fill", init=(OBS * CAPP).astype(float))
    r_dp = simulate(kd, CAPP, tv, "fill", init=S_.astype(float))
    r_ss = simulate(kd, CAPP, tv, "sS", s_lvl=reorder_levels(R, S=S_), init=S_.astype(float))
    row(f"F {nm} | observed slots, fill", r_obs, OBS, dict(sched=nm, alloc_type="observed", pol="fill"))
    row(f"F {nm} | DP slots, fill", r_dp, kd, dict(sched=nm, alloc_type="DP", pol="fill"))
    row(f"F {nm} | DP slots, (R,s,S)", r_ss, kd, dict(sched=nm, alloc_type="DP", pol="sS"))

# ---------------- telemetry trigger (visit when a product reaches the level covering the next 3 days)
kd2, _ = dp_alloc(2.0, CAPP)
S2 = kd2 * CAPP
trig = np.minimum(reorder_levels(3.0, S=S2), S2 - 1)
row("T telemetry trigger, DP slots, fill", trigger_sim(kd2, CAPP, trig), kd2, dict(sched="trigger"))

# ---------------- nominal-capacity sensitivity (does the slot-capacity assumption change the conclusion?)
for nm, wd in [("3/wk Mon-Wed-Fri", [0, 2, 4]), ("2/wk Mon-Thu", [0, 3]), ("1/wk Mon", [0])]:
    tv = schedule(wd); v = len(tv) / 13
    kd, _ = dp_alloc(v, P.cap.values)
    row(f"N {nm} | nominal cap, DP slots, fill", simulate(kd, P.cap.values, tv, "fill", init=(kd * P.cap.values).astype(float)), kd)
    row(f"N {nm} | nominal cap, observed slots, fill", simulate(OBS, P.cap.values, tv, "fill", init=(OBS * P.cap.values).astype(float)), OBS)

# ---------------- high-season sensitivity: scale demand (pre-test 13 weeks were 1.59x the test period)
import sim
for mult in (1.6, 2.0):
    sim.MULT = mult
    for nm, wd in [("3/wk Mon-Wed-Fri", [0, 2, 4]), ("2/wk Mon-Thu", [0, 3]), ("1/wk Mon", [0])]:
        tv = schedule(wd); v = len(tv) / 13; R = 7 / len(wd)
        kd, _ = dp_alloc(v, CAPP, mult=mult); S_ = kd * CAPP
        row(f"M x{mult} {nm} | DP slots, (R,s,S)", simulate(kd, CAPP, tv, "sS", s_lvl=reorder_levels(R, S=S_, mult=mult), init=S_.astype(float)), kd, dict(mult=mult, sched=nm))
        row(f"M x{mult} {nm} | observed slots, fill", simulate(OBS, CAPP, tv, "fill", init=(OBS * CAPP).astype(float)), OBS, dict(mult=mult, sched=nm))
    row(f"M x{mult} operator rule at actual visits", simulate(np.ones(len(pids)), OP.S_op.values, tv_actual, "op", s_lvl=OP.s_op.values), OBS, dict(mult=mult))
sim.MULT = 1.0

out = pd.DataFrame(res).T
pd.set_option("display.width", 250)
cols = ["visits", "refills", "demand", "sales", "lost", "fill_rate", "gp", "lost_gp", "avg_stock", "hold", "net_K5", "net_K10", "net_K20"]
print(out[cols].astype(float).round(3).to_string())
print(pd.DataFrame(alloc_info).T)
alloc_tab = pd.DataFrame({"name": P.name, "abc": P.abc, "obs": OBS, "dp_nominal_2.85": kd_nom, "dp_phys_2.85": kd_act,
                          "cap_nom": P.cap, "cap_phys": CAPP, "s_abc_MWF": s_abc, "S_MWF": S_dp})
for nm in sched: alloc_tab[f"dp_{nm}"] = res[f"F {nm} | DP slots, fill"]["alloc"]
print(alloc_tab.to_string())
out.to_pickle("results.pkl"); alloc_tab.to_csv("alloc_tab.csv")
pd.to_pickle(PER, "per_product.pkl")
json.dump(alloc_info, open("alloc_info.json", "w"), indent=1, default=float)
