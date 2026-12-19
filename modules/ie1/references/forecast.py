import warnings, sys
import numpy as np, pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
import lightgbm as lgb
warnings.simplefilter("ignore")

F = sys.argv[1]
OUT = sys.argv[2]
TEST_N = 13

w = pd.read_excel(F, "Haftalık_Satış")
w.columns = ["week", "pid", "units", "rev", "gp", "spoiled", "slotvisits", "empty", "slots", "cap", "price"]
w["week"] = pd.to_datetime(w["week"])
abc = pd.read_excel(F, "ABC_Analizi", header=5)[["Ürün ID", "Ürün adı", "ABC sınıfı"]].dropna()
abc.columns = ["pid", "name", "abc"]; abc["pid"] = abc.pid.astype(int)

weeks = sorted(w.week.unique())
widx = {wk: i for i, wk in enumerate(weeks)}
w["t"] = w.week.map(widx)
T = len(weeks)
test_t = list(range(T - TEST_N, T))
origin_t = T - TEST_N - 1

# full panel (product x week) with presence flag
panel = w.set_index(["pid", "t"])
pids = sorted(w.pid.unique())

def series(pid):
    s = w[w.pid == pid].set_index("t")["units"].reindex(range(T))
    return s

# product eligibility: present in all test weeks and >=26 weeks contiguous history before test
elig = []
info = {}
for p in pids:
    s = series(p)
    if s.iloc[test_t].isna().any():
        continue
    # contiguous segment ending at origin
    k = origin_t
    while k >= 0 and not np.isnan(s.iloc[k]):
        k -= 1
    start = k + 1
    n_train = origin_t - start + 1
    if n_train < 26:
        continue
    elig.append(p)
    info[p] = dict(start=start, n_train=n_train)
print("eligible products", len(elig))

def ets_forecast(y, h, seasonal):
    y = np.asarray(y, float)
    try:
        if seasonal:
            m = ExponentialSmoothing(y, trend="add", damped_trend=True, seasonal="add",
                                     seasonal_periods=52, initialization_method="estimated").fit()
        else:
            m = ExponentialSmoothing(y, trend="add", damped_trend=True,
                                     initialization_method="estimated").fit()
        f = m.forecast(h)
    except Exception:
        f = np.repeat(y[-1], h)
    return np.maximum(f, 0)

# ---------- LightGBM global model features ----------
def build_features(h):
    rows = []
    for p in pids:
        s = series(p)
        pr = w[w.pid == p].set_index("t")["price"].reindex(range(T))
        df = pd.DataFrame({"y": s, "price": pr.ffill()})
        df["pid"] = p; df["t"] = range(T)
        for L in range(h, h + 4):
            df[f"lag{L}"] = s.shift(L)
        df["lag52"] = s.shift(52)
        base = s.shift(h)
        df["rm4"] = base.rolling(4, min_periods=2).mean()
        df["rm8"] = base.rolling(8, min_periods=4).mean()
        df["rs4"] = base.rolling(4, min_periods=2).std()
        df["woy"] = [pd.Timestamp(weeks[i]).isocalendar()[1] for i in range(T)]
        df["month"] = [pd.Timestamp(weeks[i]).month for i in range(T)]
        rows.append(df)
    d = pd.concat(rows)
    d = d[d.y.notna() & d[f"lag{h}"].notna()]
    d["pid"] = d.pid.astype("category")
    return d

def gbm_predict(h):
    d = build_features(h)
    feats = [c for c in d.columns if c not in ("y", "t")]
    preds = {}
    for tt in test_t:
        o = tt - h  # forecast origin
        tr = d[d.t <= o]
        te = d[(d.t == tt) & d.pid.isin(elig)]
        m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=15,
                              min_child_samples=20, subsample=0.8, subsample_freq=1,
                              colsample_bytree=0.8, verbose=-1, random_state=42)
        m.fit(tr[feats], tr.y, categorical_feature=["pid"])
        for p, v in zip(te.pid.astype(int), m.predict(te[feats])):
            preds[(p, tt)] = max(v, 0)
    return preds

results = []
for h in (1, 4):
    gb = gbm_predict(h)
    for p in elig:
        s = series(p).values
        st = info[p]["start"]
        for tt in test_t:
            o = tt - h
            hist = s[st:o + 1]
            seasonal = info[p]["n_train"] >= 104
            f_naive = s[o]
            f_snaive = s[tt - 52] if tt - 52 >= 0 and not np.isnan(s[tt - 52]) else s[o]
            f_ets = ets_forecast(hist, h, seasonal)[-1]
            results.append(dict(h=h, pid=p, t=tt, week=weeks[tt], actual=s[tt],
                                naive=f_naive, snaive=f_snaive, ets=f_ets, gbm=gb[(p, tt)],
                                ets_type="Seasonal HW" if seasonal else "Damped Holt"))
    print("done h", h)

r = pd.DataFrame(results)
# censor flag and scale
emp = w.set_index(["pid", "t"])["empty"]
r["censored"] = [emp.get((p, t), 0) > 0 for p, t in zip(r.pid, r.t)]
scale = {}
for p in elig:
    s = series(p).values
    st = info[p]["start"]
    y = s[st:origin_t + 1]
    scale[p] = np.mean(np.abs(np.diff(y)))
r["scale"] = r.pid.map(scale)
r["n_train"] = r.pid.map(lambda p: info[p]["n_train"])
r = r.merge(abc, on="pid", how="left")
# zero share in training (intermittency)
zs = {}
for p in elig:
    s = series(p).values; st = info[p]["start"]
    zs[p] = np.mean(s[st:origin_t + 1] == 0)
r["zero_share_train"] = r.pid.map(zs)
r.to_csv(OUT, index=False)
print(r.groupby("h").size())
