import sys, numpy as np, pandas as pd
r = pd.read_csv(sys.argv[1], parse_dates=["week"])
M = ["naive", "snaive", "ets", "gbm"]

def summarize(d):
    out = {}
    for m in M:
        e = (d[m] - d.actual)
        mase_p = (e.abs().groupby(d.pid).mean() / d.groupby("pid").scale.first())
        nz = d.actual > 0
        out[m] = dict(
            MASE=mase_p.mean(), MASE_med=mase_p.median(),
            WAPE=e.abs().sum() / d.actual.sum(),
            MAPE=(e[nz].abs() / d.actual[nz]).mean(),
            Bias=e.sum() / d.actual.sum(),
            wins=None)
    return pd.DataFrame(out).T

for h in (1, 4):
    d = r[r.h == h]
    print(f"\n===== h={h}  products={d.pid.nunique()} obs={len(d)}  MAPE coverage={ (d.actual>0).mean():.3f}")
    print(summarize(d).round(3))
    # product-level wins
    mp = {m: (d[m]-d.actual).abs().groupby(d.pid).mean() for m in M}
    best = pd.DataFrame(mp).idxmin(axis=1).value_counts(); print("best per product:", best.to_dict())
    for g, dd in d.groupby("abc"):
        print(f"-- ABC {g}: n_prod={dd.pid.nunique()}")
        print(summarize(dd)[["MASE", "WAPE", "Bias"]].round(3))
    inter = d[d.zero_share_train > 0.1]
    print("intermittent (>10% zero weeks train):", inter.pid.nunique())
    if len(inter): print(summarize(inter)[["MASE", "WAPE"]].round(3))
    print("censored share of test obs:", d.censored.mean().round(3))
    print("uncensored only:"); print(summarize(d[~d.censored])[["MASE", "WAPE", "Bias"]].round(3))
    print("ets types:", d.groupby("ets_type").pid.nunique().to_dict())
    for typ, dd in d.groupby("ets_type"):
        print(typ); print(summarize(dd)[["MASE", "WAPE"]].round(3))
print(r[r.h==1].groupby("pid").agg(name=("name","first"),abc=("abc","first"),n=("n_train","first"),z=("zero_share_train","first"),cens=("censored","mean"),act=("actual","mean")).sort_values("act",ascending=False).round(2).to_string())
