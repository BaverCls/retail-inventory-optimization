"""IE-2 Progress Report 4 - assortment + replenishment simulation for vending machine 9561.

Inputs : data/reference/Otomat_9561_Veri_Seti.xlsx (team workbook; a local data.xlsx overrides it), assort.csv (IE-1 -> IE-2 handoff,
         produced by IE-1's assort.py; same content as sheet IE1_to_IE2).
Test period and product set follow the joint decisions D1-D8 of IE-1 Report 4.
"""
import numpy as np, pandas as pd
from scipy.stats import norm

H_WEEKS = 13
TEST0 = pd.Timestamp("2008-11-24")
ABC_Z = {"A": norm.ppf(0.95), "B": norm.ppf(0.90), "C": norm.ppf(0.85)}
H_RATE = 0.25 / 365          # holding cost: 25 % of unit cost per year
COST = dict(K=10.0, k=0.10)  # base: visit cost, refill handling cost per product refilled

# ------------------------------------------------------------------ data
import os
from pathlib import Path

# team workbook: a local data.xlsx if present, otherwise the curated workbook of the repository
REPO_WORKBOOK = Path(__file__).resolve().parents[3] / "data" / "reference" / "Otomat_9561_Veri_Seti.xlsx"
WORKBOOK = "data.xlsx" if os.path.exists("data.xlsx") else REPO_WORKBOOK
s = pd.read_pickle("slot.pkl") if os.path.exists("slot.pkl") else None
if s is None:
    s = pd.read_excel(WORKBOOK, "Slot_Ziyaret"); s["ts"] = pd.to_datetime(s["Ziyaret zamanı"])
P = pd.read_csv("assort.csv").set_index("pid")
pids = list(P.index)

pre = s[s.ts < TEST0]
t_start = pre.ts.max()
win = s[(s.ts >= t_start) & s["Ürün ID"].isin(pids)]
visits = sorted(win.ts.unique())            # t_start + 37 test visits
test_visits = visits[1:]

pv = (win.groupby(["ts", "Ürün ID"])
         .agg(arr=("Varış stoku", "sum"), sold=("Satılan (adet)", "sum"), end=("Ziyaret sonu stok", "sum"),
              added=("Eklenen", "sum"), nslot=("Slot ID", "count"), capnom=("Slot kapasitesi", "sum"))
         .reset_index())
SOLD = pv.pivot(index="ts", columns="Ürün ID", values="sold")[pids]
ARR = pv.pivot(index="ts", columns="Ürün ID", values="arr")[pids]
END = pv.pivot(index="ts", columns="Ürün ID", values="end")[pids]
ADDED = pv.pivot(index="ts", columns="Ürün ID", values="added")[pids]

# physical slot capacity: 95th percentile of end-of-visit stock per slot, 2008 before the test
p08 = s[(s.ts >= "2008-01-01") & (s.ts < TEST0)]
slot_c95 = p08.groupby("Slot ID")["Ziyaret sonu stok"].quantile(0.95)
slot_nom = p08.groupby("Slot ID")["Slot kapasitesi"].median()
last_alloc = pre[pre.ts == t_start]
ratio = (slot_c95 / slot_nom)
P["phys_ratio"] = last_alloc.assign(r=last_alloc["Slot ID"].map(ratio)).groupby("Ürün ID").r.mean()
P["cap_phys"] = np.floor(P.cap * P.phys_ratio)

# ------------------------------------------------------------------ demand reconstruction
days = np.array([(test_visits[j] - visits[j]).total_seconds() / 86400 for j in range(len(test_visits))])
sold = SOLD.loc[test_visits].values.astype(float)
cens = (ARR.loc[test_visits].values == 0)
rate = {}
for i, p in enumerate(pids):
    u = ~cens[:, i]
    rate[p] = sold[u, i].sum() / days[u].sum() if days[u].sum() > 0 else 0.0
r = np.array([rate[p] for p in pids])
dem = np.where(cens, np.maximum(sold, r[None, :] * days[:, None]), sold)
CUM = np.vstack([np.zeros(len(pids)), np.cumsum(dem, axis=0)])         # cumulative demand at visit times
TT = np.array([(v - t_start).total_seconds() / 86400 for v in visits])   # visit times in days
HOR = TT[-1]


MULT = 1.0   # demand multiplier for high-season sensitivity


def cumdem(t):
    """cumulative demand vector at time t (days from t_start), linear within observed intervals"""
    return MULT * np.array([np.interp(t, TT, CUM[:, i]) for i in range(len(pids))])


# ------------------------------------------------------------------ assortment (IE-1 value function, IE-2 model)
KMAX = 5


def exp_sales(mu, sd, Q):
    sd = max(sd, np.sqrt(max(mu, 1e-6)))
    if Q <= 0: return 0.0
    x = np.linspace(0, Q, 400)
    return float(np.trapezoid(1 - norm.cdf(x, mu, sd), x))


def value_table(v, cap, dcol="d_week", fixed=0.0, tb=0.0, mult=1.0):
    """expected 13-week gross profit of k slots; tb>0 adds a tiny tie-break that gives otherwise
    worthless spare slots to higher-demand products (does not change reported values)"""
    V = np.zeros((len(P), KMAX + 1))
    for i, (p, row) in enumerate(P.iterrows()):
        mu = mult * row[dcol] / v; sd = np.sqrt(mult) * row.sigma_week / np.sqrt(v)
        for k in range(1, KMAX + 1):
            V[i, k] = H_WEEKS * v * exp_sales(mu, sd, k * cap[p]) * row.margin - fixed * H_WEEKS + tb * k * row[dcol]
    return V


def dp(V, C):
    n = V.shape[0]
    best = np.full((n + 1, C + 1), -1e18); best[0, :] = 0
    ch = np.zeros((n + 1, C + 1), int)
    for i in range(1, n + 1):
        for c in range(C + 1):
            for k in range(0, min(KMAX, c) + 1):
                val = best[i - 1, c - k] + V[i - 1, k]
                if val > best[i, c]: best[i, c] = val; ch[i, c] = k
    ks, c = [], C
    for i in range(n, 0, -1):
        ks.append(ch[i, c]); c -= ch[i, c]
    return best[n, C], np.array(ks[::-1])


def greedy(V, C):
    n = V.shape[0]; k = np.zeros(n, int)
    for _ in range(C):
        g = np.array([V[i, k[i] + 1] - V[i, k[i]] if k[i] < KMAX else -1e18 for i in range(n)])
        i = g.argmax()
        if g[i] <= 0: break
        k[i] += 1
    return sum(V[i, k[i]] for i in range(n)), k


C_SLOTS = int(P.obs_slots.sum())

# ------------------------------------------------------------------ simulation engine
def avg_stock(x0, d):
    if x0 <= 0: return 0.0
    if d <= x0: return x0 - d / 2
    return (x0 / d) * x0 / 2


def simulate(slots, capslot, times, policy, s_lvl=None, init=None, hist=False, cost=None):
    """slots: array of slots per product; capslot: units per slot (array);
    times: visit times (days from t_start, ascending, last may be < HOR);
    policy: 'fill' | 'sS' | 'cost' | 'op' ; hist=True replays the operator's real end stocks."""
    cost = cost or COST
    S = slots * capslot
    x = (END.loc[t_start].values.astype(float) if init is None else init.copy())
    n = len(pids)
    sales = np.zeros(n); lost = np.zeros(n); inv_days = np.zeros(n)
    refills = 0; nvis = 0; added = np.zeros(n)
    pts = [0.0] + list(times) + ([HOR] if times[-1] < HOR - 1e-9 else [])
    is_visit = [False] + [True] * len(times) + ([False] if times[-1] < HOR - 1e-9 else [])
    prevD = cumdem(0.0)
    for j in range(1, len(pts)):
        D = cumdem(pts[j]); d = D - prevD; prevD = D
        sl = np.minimum(x, d)
        inv_days += np.array([avg_stock(x[i], d[i]) for i in range(n)]) * (pts[j] - pts[j - 1])
        sales += sl; lost += d - sl; x = x - sl
        if not is_visit[j]: continue
        nvis += 1
        if hist:
            vt = visits[np.argmin([abs((v - t_start).total_seconds() / 86400 - pts[j]) for v in visits])]
            newx = END.loc[vt].values.astype(float)
        elif policy == "fill":
            newx = np.where(x < S, S, x)
        elif policy in ("sS", "op"):
            newx = np.where(x <= s_lvl, np.maximum(S, x), x)
        elif policy == "cost":
            # refill if expected lost margin until next planned visit exceeds handling cost
            R = s_lvl["R"]; mu = s_lvl["d"] * R; sd = np.maximum(s_lvl["sd"] * np.sqrt(R), np.sqrt(np.maximum(mu, 1e-6)))
            z = (x - mu) / sd
            el = sd * (norm.pdf(z) - z * (1 - norm.cdf(z)))       # E[(D-x)^+]
            newx = np.where((s_lvl["m"] * el > cost["k"]) & (x < S), S, x)
        add = np.maximum(newx - x, 0)
        refills += int((add > 0).sum()); added += add; x = newx
    m = P.margin.values; uc = P.cost.values
    gp = (sales * m).sum(); hold = (inv_days * uc).sum() * H_RATE
    return dict(demand=float((sales + lost).sum()), sales=float(sales.sum()), lost=float(lost.sum()),
                fill_rate=float(sales.sum() / (sales + lost).sum()), gp=float(gp), lost_gp=float((lost * m).sum()),
                visits=nvis, refills=refills, units_added=float(added.sum()),
                avg_stock=float(inv_days.sum() / HOR), hold=float(hold),
                per_prod=pd.DataFrame({"sales": sales, "lost": lost, "avg_stock": inv_days / HOR}, index=pids))


def net(res, K=COST["K"], k=COST["k"], hmult=1.0):
    return res["gp"] - K * res["visits"] - k * res["refills"] - hmult * res["hold"]


def schedule(weekdays, hour=6.0):
    """visit times on given weekdays (0=Mon) within (0, HOR]"""
    out = []
    d0 = t_start.normalize()
    for dd in range(0, int(HOR) + 2):
        day = d0 + pd.Timedelta(days=dd)
        t = (day + pd.Timedelta(hours=hour) - t_start).total_seconds() / 86400
        if day.dayofweek in weekdays and 0 < t <= HOR + 1e-9:
            out.append(t)
    return out


def reorder_levels(R_days, dcol="d_week", zmap=ABC_Z, S=None, mult=1.0):
    d = mult * P[dcol].values / 7; sd = np.sqrt(mult) * P.sigma_week.values / np.sqrt(7)
    z = P.abc.map(zmap).values
    s_ = d * R_days + z * sd * np.sqrt(R_days)
    return np.minimum(np.ceil(s_), S) if S is not None else np.ceil(s_)
