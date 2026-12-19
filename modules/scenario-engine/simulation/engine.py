"""Discrete-time (daily) Monte Carlo simulation of the vending machine.

Each simulated day:
1. On a service day (not day 0), every slot is filled up to its fill target
   ``min(par_level, capacity)``; day 0 starts full. With ``reorder_points``
   (an (s, S) rule) a product is refilled only if its stock is at or below s;
   S is the fill target of its slots.
2. Each product receives first-choice demand drawn from its daily NB model
   (weekend days scaled by the weekend factor). Optionally all products share
   one random demand level per weekend (``DemandModel.weekend_sd``), which
   makes weekend sales vary together, as observed.
3. Demand is served from the product's slots while stock lasts.
4. Each unserved customer walks away with probability ``walk_away_prob``;
   otherwise they pick another in-stock product with probability proportional
   to its market share (share of total mean demand). If nothing is in stock the
   sale is lost.

A slot-plan row with capacity 0 keeps a product in the demand model without
shelf space: its customers still arrive and must substitute or walk away. This
is how an assortment that drops a product is simulated.

Random numbers come from separate streams per (replication, product) and per
replication for substitution, so scenarios compared with the same seed use
common random numbers.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


@dataclass(frozen=True)
class DemandModel:
    """Per-product daily demand (weekday mean and NB shape) plus the weekend factor.

    ``weekend_sd``: standard deviation of a common weekend demand level (Gamma,
    mean 1) shared by all products and by Saturday and Sunday of one weekend.
    0 means no common level (each product and day independent).
    """

    params: pd.DataFrame  # product_id, mean_daily, shape
    weekend_factor: float
    weekend_sd: float = 0.0


def draw_demand(
    product_ids: np.ndarray,
    lam: np.ndarray,
    shape: np.ndarray,
    weekday: np.ndarray,
    demand: DemandModel,
    seed: int,
    rep: int,
) -> np.ndarray:
    """First-choice demand per (day, product) for one replication.

    Weekday demand of product i is NB(mean ``lam[i]``, shape ``shape[i]``); a
    weekend day has mean ``weekend_factor * lam[i]``, multiplied by the common
    weekend level when ``weekend_sd > 0``. One stream per (replication, product)
    and one for the weekend levels keep common random numbers across scenarios.
    """
    if demand.weekend_sd < 0:
        raise ValueError("weekend_sd must be >= 0")
    is_weekend = weekday >= 5
    day_factor = np.where(is_weekend, demand.weekend_factor, 1.0)
    level = 1.0
    if demand.weekend_sd > 0:
        k = 1.0 / demand.weekend_sd**2
        weekend_no = np.cumsum(weekday == 5)  # Saturday and Sunday share one draw
        draws = np.random.default_rng([seed, rep, 3]).gamma(k, 1.0 / k, size=weekend_no.max() + 1)
        level = np.where(is_weekend, draws[weekend_no], 1.0)
    dem = np.empty((len(weekday), len(product_ids)), dtype=np.int64)
    for i, pid in enumerate(product_ids):
        rng_d = np.random.default_rng([seed, rep, 1, int(pid)])
        dem[:, i] = rng_d.negative_binomial(shape[i] * day_factor, shape[i] / (shape[i] + lam[i] * level))
    return dem


@dataclass(frozen=True)
class Scenario:
    """Settings for one simulated plan. ``slot_plan`` defines the shelf."""

    slot_plan: pd.DataFrame  # slot_id, product_id, capacity, par_level, unit_price, unit_cost
    name: str = "baseline"
    restock_weekdays: tuple[int, ...] = (0, 1, 2, 3, 4)  # 0 = Monday
    restock_every_days: int | None = None  # if set, overrides restock_weekdays
    walk_away_prob: float = 0.5  # ASSUMPTION: not observable in the data
    demand_multiplier: float = 1.0
    horizon_days: int = 30
    replications: int = 1000
    start_weekday: int = 0
    seed: int = 2026
    keep_trace: bool = False  # keep the day-by-day path of replication 0
    # (s, S) rule: product_id -> s (units). None = refill every product at every visit.
    reorder_points: dict[int, int] | None = None

    def settings(self) -> dict:
        d = asdict(self)
        d.pop("slot_plan")
        if self.reorder_points is not None:
            d["reorder_points"] = {str(k): int(v) for k, v in self.reorder_points.items()}
        d["n_slots"] = int((self.slot_plan["capacity"] > 0).sum())
        d["products"] = sorted(int(p) for p in self.slot_plan["product_id"].unique())
        d["shelf_capacity_units"] = int(self.slot_plan["capacity"].sum())
        return d


@dataclass
class ScenarioResult:
    scenario: dict
    replications: pd.DataFrame  # one row of KPIs per replication
    summary: pd.DataFrame  # mean and 95% CI per KPI
    products: pd.DataFrame  # per-product means across replications
    trace: pd.DataFrame | None = field(default=None)

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "kpis": self.summary.reset_index().to_dict(orient="records"),
            "products": self.products.to_dict(orient="records"),
        }

    def save(self, directory: Path | str) -> Path:
        out = Path(directory) / self.scenario["name"]
        out.mkdir(parents=True, exist_ok=True)
        (out / "result.json").write_text(json.dumps(self.to_dict(), indent=2, default=float), encoding="utf-8")
        self.summary.to_csv(out / "kpi_summary.csv")
        self.products.to_csv(out / "products.csv", index=False)
        self.replications.to_csv(out / "replications.csv", index=False)
        if self.trace is not None:
            self.trace.to_csv(out / "trace_rep0.csv", index=False)
        return out


def _restock_days(sc: Scenario) -> np.ndarray:
    days = np.arange(sc.horizon_days)
    if sc.restock_every_days is not None:
        if sc.restock_every_days < 1:
            raise ValueError("restock_every_days must be >= 1")
        is_service = days % sc.restock_every_days == 0
    else:
        weekday = (sc.start_weekday + days) % 7
        is_service = np.isin(weekday, sc.restock_weekdays)
    is_service[0] = False  # day 0 starts full; no visit counted
    return is_service


def _take(stock: np.ndarray, slot_idx: np.ndarray, qty: int) -> None:
    """Remove ``qty`` units from the given slots, fullest slot first."""
    if len(slot_idx) == 1:
        stock[slot_idx[0]] -= qty
        return
    for s in slot_idx[np.argsort(-stock[slot_idx], kind="stable")]:
        take = min(stock[s], qty)
        stock[s] -= take
        qty -= take
        if qty == 0:
            return


def serve_day(
    stock: np.ndarray,
    slot_product: np.ndarray,
    slots_of: list[np.ndarray],
    demand_today: np.ndarray,
    share: np.ndarray,
    walk_away_prob: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Serve one day of first-choice demand from slot ``stock`` (updated in place).

    Unmet customers walk away with probability ``walk_away_prob``; the others
    buy another in-stock product chosen with probability proportional to
    ``share``. Returns per-product (first-choice sales, substitute sales, lost
    sales, end-of-day stock).
    """
    n_prod = len(share)
    p_stock = np.bincount(slot_product, weights=stock, minlength=n_prod).astype(np.int64)
    served = np.minimum(demand_today, p_stock)
    for i in np.flatnonzero(served):
        _take(stock, slots_of[i], int(served[i]))
    p_stock -= served
    unmet = demand_today - served
    subs = np.zeros(n_prod, dtype=np.int64)
    lost = np.zeros(n_prod, dtype=np.int64)
    if unmet.any():
        customers = np.repeat(np.arange(n_prod), unmet)
        rng.shuffle(customers)
        for c in customers:
            if rng.random() < walk_away_prob:
                lost[c] += 1
                continue
            w = share * (p_stock > 0)
            w[c] = 0.0
            total = w.sum()
            if total <= 0:
                lost[c] += 1
                continue
            j = rng.choice(n_prod, p=w / total)
            _take(stock, slots_of[j], 1)
            p_stock[j] -= 1
            subs[j] += 1
    return served, subs, lost, p_stock


def run_scenario(scenario: Scenario, demand: DemandModel) -> ScenarioResult:
    """Simulate ``scenario.replications`` independent runs and summarise KPIs."""
    sc = scenario
    if not 0 <= sc.walk_away_prob <= 1:
        raise ValueError("walk_away_prob must be within [0, 1]")
    plan = sc.slot_plan.reset_index(drop=True)
    product_ids = np.array(sorted(plan["product_id"].unique()))
    params = demand.params.set_index("product_id")
    missing = set(product_ids) - set(params.index)
    if missing:
        raise ValueError(f"no demand parameters for products {sorted(missing)}")

    n_prod = len(product_ids)
    p_index = {pid: i for i, pid in enumerate(product_ids)}
    slot_product = plan["product_id"].map(p_index).to_numpy()
    slots_of = [np.flatnonzero(slot_product == i) for i in range(n_prod)]
    fill_target = np.minimum(plan["par_level"], plan["capacity"]).to_numpy().astype(np.int64)

    prices = plan.groupby("product_id")[["unit_price", "unit_cost"]].mean().loc[product_ids]
    price = prices["unit_price"].to_numpy()
    margin = price - prices["unit_cost"].to_numpy()

    lam = params.loc[product_ids, "mean_daily"].to_numpy() * sc.demand_multiplier
    shape = params.loc[product_ids, "shape"].to_numpy()
    share = lam / lam.sum()

    shelf_units = np.bincount(slot_product, weights=fill_target, minlength=n_prod)
    reorder = None
    if sc.reorder_points is not None:
        missing_s = [int(p) for p, u in zip(product_ids, shelf_units) if u > 0 and int(p) not in sc.reorder_points]
        if missing_s:
            raise ValueError(f"no reorder point for products {missing_s}")
        reorder = np.array([sc.reorder_points.get(int(p), 0) for p in product_ids], dtype=float)

    days = np.arange(sc.horizon_days)
    weekday = (sc.start_weekday + days) % 7
    is_service = _restock_days(sc)

    rep_rows, prod_rows, trace_rows = [], [], []
    for rep in range(sc.replications):
        # common random numbers: one demand stream per product, one for substitution
        dem = draw_demand(product_ids, lam, shape, weekday, demand, sc.seed, rep)
        rng_s = np.random.default_rng([sc.seed, rep, 2])

        stock = fill_target.copy()
        first = np.zeros(n_prod, dtype=np.int64)
        subs_in = np.zeros(n_prod, dtype=np.int64)
        lost = np.zeros(n_prod, dtype=np.int64)
        stockout_days = np.zeros(n_prod, dtype=np.int64)
        weekend_stockouts = 0
        visits = restocked = refills = 0
        stock_sum = 0.0

        for t in days:
            if is_service[t]:
                gap = np.maximum(fill_target - stock, 0)
                if reorder is not None:
                    level = np.bincount(slot_product, weights=stock, minlength=n_prod)
                    gap = gap * (level <= reorder)[slot_product]
                refills += int((np.bincount(slot_product, weights=gap, minlength=n_prod) > 0).sum())
                restocked += int(gap.sum())
                stock += gap
                visits += 1
            d = dem[t]
            served, subs_today, lost_today, p_stock = serve_day(
                stock, slot_product, slots_of, d, share, sc.walk_away_prob, rng_s
            )
            first += served
            subs_in += subs_today
            lost += lost_today
            short = d > served
            stockout_days += short
            if weekday[t] >= 5:
                weekend_stockouts += int(short.sum())
            stock_sum += stock.sum()
            if sc.keep_trace and rep == 0:
                for i, pid in enumerate(product_ids):
                    trace_rows.append(
                        {"day": int(t), "weekday": WEEKDAY_NAMES[weekday[t]], "service_day": bool(is_service[t]),
                         "product_id": int(pid), "demand": int(d[i]), "first_choice_sales": int(served[i]),
                         "substitute_sales": int(subs_today[i]), "end_stock": int(p_stock[i])}
                    )

        customers_total = int(dem.sum())
        sold = first + subs_in
        rep_rows.append(
            {
                "replication": rep,
                "customers": customers_total,
                "units_sold": int(sold.sum()),
                "first_choice_sales": int(first.sum()),
                "substitute_sales": int(subs_in.sum()),
                "lost_sales": int(lost.sum()),
                "fill_rate": sold.sum() / customers_total if customers_total else np.nan,
                "first_choice_fill_rate": first.sum() / customers_total if customers_total else np.nan,
                "revenue": float(sold @ price),
                "gross_profit": float(sold @ margin),
                "lost_revenue_first_choice": float(lost @ price),
                "stockout_product_days": int(stockout_days.sum()),
                "weekend_stockout_product_days": weekend_stockouts,
                "restock_visits": visits,
                "units_restocked": restocked,
                "product_refills": refills,
                "avg_end_of_day_stock": stock_sum / sc.horizon_days,
            }
        )
        prod_rows.append(
            pd.DataFrame(
                {"product_id": product_ids, "demand": dem.sum(axis=0), "first_choice_sales": first,
                 "substitute_sales": subs_in, "lost_sales": lost, "stockout_days": stockout_days}
            )
        )

    reps = pd.DataFrame(rep_rows)
    products = pd.concat(prod_rows).groupby("product_id").mean().reset_index()
    products["fill_rate_first_choice"] = products["first_choice_sales"] / products["demand"]
    products["share"] = share
    products["slots"] = [int((fill_target[s] > 0).sum()) for s in slots_of]
    products["shelf_units"] = [int(fill_target[s].sum()) for s in slots_of]
    trace = pd.DataFrame(trace_rows) if sc.keep_trace else None
    return ScenarioResult(scenario=sc.settings(), replications=reps, summary=summarise(reps), products=products, trace=trace)


def summarise(reps: pd.DataFrame, confidence: float = 0.95) -> pd.DataFrame:
    """Mean, standard deviation and t-based confidence interval of each KPI."""
    kpis = reps.drop(columns=["replication"])
    n = len(kpis)
    mean = kpis.mean()
    std = kpis.std(ddof=1) if n > 1 else kpis.std(ddof=0)
    half = stats.t.ppf(0.5 + confidence / 2, df=max(n - 1, 1)) * std / np.sqrt(n)
    return pd.DataFrame({"mean": mean, "std": std, "ci_low": mean - half, "ci_high": mean + half})


__all__ = ["DemandModel", "Scenario", "ScenarioResult", "draw_demand", "run_scenario", "serve_day", "summarise"]
