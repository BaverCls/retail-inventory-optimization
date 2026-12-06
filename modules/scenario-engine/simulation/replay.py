"""Historical replay: run the daily simulation on the real visit calendar.

Instead of a stylised policy (fill to par, Mon-Fri), the replay restores every
slot to the stock the operator actually left at each historical service event
(``end_stock`` in the workbook), then lets simulated demand deplete it until
the next event. Sales between two events are compared with the units sold the
workbook records at the later event, and a product counts as sold out on
arrival when all of its slots are empty, as in the source data.

The daily mechanics (first-choice demand, substitution, walk-away) are the same
``engine.serve_day`` used by ``engine.run_scenario``. Demand streams are seeded
per (replication, product), so runs that differ only in ``walk_away_prob`` or
``demand_multiplier`` use common random numbers.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from simulation import data
from simulation.engine import DemandModel, serve_day


@dataclass(frozen=True)
class ReplayInput:
    """Historical calendar and shelf states for one period.

    events: event_id, service_date (sorted). Event 0 only sets the initial shelf.
    states: event_id, slot_id, product_id, end_stock: shelf left by each event.
    observed: event_id, product_id, units_sold, empty_on_arrival for events 1..n,
        attributed to the product that occupied the slot during the interval.
    """

    events: pd.DataFrame
    states: pd.DataFrame
    observed: pd.DataFrame


def build_replay_input(ds: data.Dataset, start: pd.Timestamp, end: pd.Timestamp) -> ReplayInput:
    """Service events with ``start <= service_date <= end`` and the shelf they left."""
    v = ds.visits.assign(service_date=data.service_dates(ds.visits["visited_at"]))
    v = v[(v["service_date"] >= start) & (v["service_date"] <= end)]
    if v["service_date"].nunique() < 2:
        raise ValueError("a replay needs at least two service events")
    v = v.assign(event_id=v.groupby("service_date")["visit_id"].transform("first"))
    events = v.groupby("event_id", as_index=False)["service_date"].first().sort_values("service_date")
    events = events.reset_index(drop=True)

    slots = ds.slots.merge(v[["visit_id", "event_id", "visited_at"]], on="visit_id")
    slots = slots.sort_values(["event_id", "visited_at"])
    states = (
        slots.groupby(["event_id", "slot_id"], as_index=False)
        .last()[["event_id", "slot_id", "product_id", "end_stock"]]
    )

    # The product that sat in a slot during an interval is the one the previous
    # event left there; this also attributes sales correctly on product changes.
    shelf: dict[str, int] = {}
    rows = []
    for k, eid in enumerate(events["event_id"]):
        if k > 0:
            ev = slots[slots["event_id"] == eid]
            first_visit = ev[ev["visit_id"] == ev["visit_id"].iloc[0]]
            sold = ev.assign(product=ev["slot_id"].map(shelf)).dropna(subset=["product"])
            sold = sold.groupby("product")["units_sold"].sum()
            arrival = first_visit.assign(product=first_visit["slot_id"].map(shelf)).dropna(subset=["product"])
            empty = arrival.groupby("product")["arrival_stock"].apply(lambda s: bool((s <= 0).all()))
            for pid in sorted(set(shelf.values())):
                rows.append(
                    {"event_id": eid, "product_id": int(pid), "units_sold": int(sold.get(pid, 0)),
                     "empty_on_arrival": bool(empty.get(pid, False))}
                )
        st = states[states["event_id"] == eid]
        shelf.update(dict(zip(st["slot_id"], st["product_id"].astype(int))))
    observed = pd.DataFrame(rows)
    return ReplayInput(events=events, states=states, observed=observed)


@dataclass
class ReplayResult:
    events: pd.DataFrame  # event_id, service_date for the compared events (1..n)
    product_ids: np.ndarray
    sold: np.ndarray  # (replications, events, products) units sold in the interval
    first_choice: np.ndarray  # same shape, first-choice part of ``sold``
    lost: np.ndarray  # same shape, customers who left without buying
    empty: np.ndarray  # same shape, bool: all slots of the product empty on arrival
    on_shelf: np.ndarray  # (events, products) bool: product held a slot in the interval

    def event_totals(self) -> np.ndarray:
        """Machine units sold per event, shape (replications, events)."""
        return self.sold.sum(axis=2)

    def long_table(self) -> pd.DataFrame:
        """Per (event, product) means across replications, for products on the shelf."""
        k, i = np.nonzero(self.on_shelf)
        return pd.DataFrame(
            {
                "event_id": self.events["event_id"].to_numpy()[k],
                "service_date": self.events["service_date"].to_numpy()[k],
                "product_id": self.product_ids[i],
                "sim_units_sold": self.sold.mean(axis=0)[k, i],
                "sim_first_choice": self.first_choice.mean(axis=0)[k, i],
                "sim_lost": self.lost.mean(axis=0)[k, i],
                "sim_empty_rate": self.empty.mean(axis=0)[k, i],
            }
        )


def simulate_replay(
    inp: ReplayInput,
    demand: DemandModel,
    walk_away_prob: float,
    replications: int = 200,
    seed: int = 2026,
    demand_multiplier: float = 1.0,
) -> ReplayResult:
    """Replay the calendar ``replications`` times with simulated demand."""
    if not 0 <= walk_away_prob <= 1:
        raise ValueError("walk_away_prob must be within [0, 1]")
    events = inp.events
    product_ids = np.array(sorted(inp.states["product_id"].astype(int).unique()))
    params = demand.params.set_index("product_id")
    missing = set(product_ids) - set(params.index)
    if missing:
        raise ValueError(f"no demand parameters for products {sorted(missing)}")
    n_prod = len(product_ids)
    p_index = {int(pid): i for i, pid in enumerate(product_ids)}
    slot_ids = sorted(inp.states["slot_id"].unique())
    s_index = {s: j for j, s in enumerate(slot_ids)}
    dummy = n_prod  # product index of a slot that holds nothing yet

    lam = params.loc[product_ids, "mean_daily"].to_numpy() * demand_multiplier
    shape = params.loc[product_ids, "shape"].to_numpy()
    nb_p = shape / (shape + lam)
    share = np.append(lam / lam.sum(), 0.0)

    dates = pd.date_range(events["service_date"].iloc[0], events["service_date"].iloc[-1], freq="D")
    dates = dates[:-1]  # demand days up to the last event
    weekday = dates.day_of_week.to_numpy()
    day_factor = np.where(weekday >= 5, demand.weekend_factor, 1.0)
    event_day = {d: k for k, d in enumerate(events["service_date"])}
    day_event = np.array([event_day.get(d, -1) for d in dates])

    # shelf state per event as arrays: product index and stock per slot
    st_prod = np.full((len(events), len(slot_ids)), -1, dtype=np.int64)
    st_stock = np.full((len(events), len(slot_ids)), -1, dtype=np.int64)
    ek = {e: k for k, e in enumerate(events["event_id"])}
    for row in inp.states.itertuples(index=False):
        k, j = ek[row.event_id], s_index[row.slot_id]
        st_prod[k, j] = p_index[int(row.product_id)]
        st_stock[k, j] = max(int(row.end_stock), 0)

    n_ev = len(events) - 1
    sold = np.zeros((replications, n_ev, n_prod), dtype=np.int64)
    first_choice = np.zeros_like(sold)
    lost = np.zeros_like(sold)
    empty = np.zeros((replications, n_ev, n_prod), dtype=bool)
    on_shelf = np.zeros((n_ev, n_prod), dtype=bool)

    for rep in range(replications):
        dem = np.empty((len(dates), n_prod), dtype=np.int64)
        for i, pid in enumerate(product_ids):
            rng_d = np.random.default_rng([seed, rep, 1, int(pid)])
            dem[:, i] = rng_d.negative_binomial(shape[i] * day_factor, nb_p[i])
        rng_s = np.random.default_rng([seed, rep, 2])

        slot_product = np.full(len(slot_ids), dummy, dtype=np.int64)
        stock = np.zeros(len(slot_ids), dtype=np.int64)
        acc_sold = np.zeros(n_prod + 1, dtype=np.int64)
        acc_first = np.zeros(n_prod + 1, dtype=np.int64)
        acc_lost = np.zeros(n_prod + 1, dtype=np.int64)
        listed = np.zeros(n_prod + 1, dtype=bool)
        slots_of: list[np.ndarray] = []
        for t in range(len(dates)):
            k = day_event[t]
            if k >= 0:
                if k > 0:
                    p_stock = np.bincount(slot_product, weights=stock, minlength=n_prod + 1)
                    sold[rep, k - 1] = acc_sold[:n_prod]
                    first_choice[rep, k - 1] = acc_first[:n_prod]
                    lost[rep, k - 1] = acc_lost[:n_prod]
                    empty[rep, k - 1] = (p_stock[:n_prod] == 0) & listed[:n_prod]
                    on_shelf[k - 1] = listed[:n_prod]
                    acc_sold[:] = acc_first[:] = acc_lost[:] = 0
                touched = st_prod[k] >= 0
                slot_product[touched] = st_prod[k][touched]
                stock[touched] = st_stock[k][touched]
                listed = np.bincount(slot_product, minlength=n_prod + 1) > 0
                listed[dummy] = False
                slots_of = [np.flatnonzero(slot_product == i) for i in range(n_prod + 1)]
            d = np.append(dem[t], 0) * listed
            served, subs, lost_today, _ = serve_day(stock, slot_product, slots_of, d, share, walk_away_prob, rng_s)
            acc_sold += served + subs
            acc_first += served
            acc_lost += lost_today
        # close the last interval
        p_stock = np.bincount(slot_product, weights=stock, minlength=n_prod + 1)
        sold[rep, -1] = acc_sold[:n_prod]
        first_choice[rep, -1] = acc_first[:n_prod]
        lost[rep, -1] = acc_lost[:n_prod]
        empty[rep, -1] = (p_stock[:n_prod] == 0) & listed[:n_prod]
        on_shelf[-1] = listed[:n_prod]

    return ReplayResult(
        events=events.iloc[1:].reset_index(drop=True), product_ids=product_ids, sold=sold,
        first_choice=first_choice, lost=lost, empty=empty, on_shelf=on_shelf,
    )


def observed_event_totals(inp: ReplayInput) -> pd.Series:
    """Machine units sold per compared event (aligned with ``ReplayResult.events``)."""
    totals = inp.observed.groupby("event_id")["units_sold"].sum()
    return totals.reindex(inp.events["event_id"].iloc[1:]).fillna(0).astype(int)


__all__ = ["ReplayInput", "ReplayResult", "build_replay_input", "observed_event_totals", "simulate_replay"]
