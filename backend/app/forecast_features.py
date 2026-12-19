"""Calendar and origin-aware features for the IE-1 Report 4 experiment."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from statistics import mean, stdev

from app.forecasting import WEEK

HORIZONS = (1, 4)
TEST_WEEKS = 13
MIN_HISTORY = 26
SEASONAL_HISTORY = 104
INTERMITTENT_THRESHOLD = 0.10
ABC_THRESHOLDS = (Decimal("0.80"), Decimal("0.95"))


@dataclass(frozen=True)
class WeeklyObservation:
    units: int
    price: Decimal | None = None
    revenue: Decimal = Decimal(0)
    stockout_flagged: bool = False


Series = dict[date, WeeklyObservation]


def continuous_history(series: Series, origin: date) -> list[WeeklyObservation]:
    history = []
    while origin in series:
        history.append(series[origin])
        origin -= WEEK
    return history[::-1]


def abc_classes(catalog: dict[int, Series], cutoff: date) -> dict[int, str]:
    revenues = {
        pid: sum((row.revenue for week, row in series.items() if week <= cutoff), Decimal(0))
        for pid, series in catalog.items() if any(week <= cutoff for week in series)
    }
    total = sum(revenues.values())
    if total <= 0:
        return {}
    cumulative, classes = Decimal(0), {}
    for pid in sorted(revenues, key=lambda pid: (-revenues[pid], pid)):
        cumulative += revenues[pid]
        share = cumulative / total
        classes[pid] = "A" if share <= ABC_THRESHOLDS[0] else "B" if share <= ABC_THRESHOLDS[1] else "C"
    return classes


class DirectFeatures:
    """Return only features available by target minus horizon, even for a missing target."""

    def __init__(self, series: Series):
        self.series = series
        known = sorted((week, float(row.price)) for week, row in series.items() if row.price is not None)
        self.price_weeks = [week for week, _ in known]
        self.prices = [price for _, price in known]

    def at(self, target: date, horizon: int) -> dict[str, float | int | None]:
        origin = target - WEEK * horizon
        lags = [self.series.get(origin - WEEK * step) for step in range(8)]
        four = [row.units for row in lags[:4] if row is not None]
        eight = [row.units for row in lags if row is not None]
        annual = self.series.get(target - timedelta(weeks=52))
        price_index = bisect_right(self.price_weeks, origin) - 1
        return {
            **{f"lag{i}": row.units if row is not None else None for i, row in enumerate(lags[:4], horizon)},
            "lag52": annual.units if annual is not None else None,
            "rm4": mean(four) if len(four) >= 2 else None,
            "rm8": mean(eight) if len(eight) >= 4 else None,
            "rs4": stdev(four) if len(four) >= 2 else None,
            "woy": target.isocalendar().week,
            "month": target.month,
            "price": self.prices[price_index] if price_index >= 0 else None,
        }
