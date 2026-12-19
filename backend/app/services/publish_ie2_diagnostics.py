"""Attach IE-2's Pareto, slow-moving and dead-stock results to the latest published plan."""

import argparse
import csv
import math
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.session import get_engine
from app.models.ie2 import IE2ProductDiagnostic, IE2Run
from app.models.retail import WeeklyProductSale

TEST_PERIOD_START = date(2008, 11, 24)
FLAGS = {"True": True, "False": False}


def read_diagnostics(path: Path) -> list[dict]:
    """Map step4.py's output columns to the stored diagnostics."""
    with path.open(encoding="utf-8", newline="") as handle:
        rows = []
        for row in csv.DictReader(handle):
            cover = float(row["cover_wk_operator"] or "inf")
            record = {
                "product_id": int(row[""]), "abc_class": row["abc_given"], "abc_class_test_period": row["abc_test"],
                "units_sold": int(row["units"]), "units_per_visit": float(row["units_per_visit"]),
                "gross_profit": float(row["gp"]), "gross_profit_share": float(row["gp_share"]),
                "longest_zero_sale_weeks": int(row["zero_sale_streak_wk"]),
                # A product without sales has no finite cover.
                "weeks_of_cover": None if math.isinf(cover) else cover,
                "slow_moving": FLAGS[row["slow_moving"]], "dead_stock": FLAGS[row["dead_stock"]],
                "dead_units_end": float(row["dead_units_end"]), "dead_value_end": float(row["dead_value_end"]),
            }
            if not all(math.isfinite(v) for v in record.values() if isinstance(v, float)):
                raise ValueError("The diagnostics contain a non-finite number")
            rows.append(record)
    return rows


def check_diagnostics(rows: list[dict], plan: dict, sales: dict[int, tuple[int, float]]) -> None:
    """Require the plan's products and the canonical test-period sales."""
    expected = {item["product_id"]: item["abc"] for item in plan["schedules"][0]["products"]}
    if len(rows) != len(expected) or {row["product_id"]: row["abc_class"] for row in rows} != expected:
        raise ValueError("The diagnostics and the published plan cover different products or classes")
    for row in rows:
        units, gross_profit = sales.get(row["product_id"], (0, 0.0))
        if row["units_sold"] != units or not math.isclose(row["gross_profit"], gross_profit, abs_tol=0.006):
            raise ValueError(f"Product {row['product_id']} disagrees with the canonical test-period sales")


def publish(path: Path) -> str:
    rows = read_diagnostics(path)
    with Session(get_engine()) as session, session.begin():
        run = session.scalar(select(IE2Run).order_by(IE2Run.created_at.desc(), IE2Run.run_id.desc()).limit(1))
        if run is None:
            raise ValueError("Publish the IE-2 plan first")
        sales = {
            product_id: (int(units), float(gross_profit))
            for product_id, units, gross_profit in session.execute(select(
                WeeklyProductSale.product_id, func.sum(WeeklyProductSale.units_sold),
                func.sum(WeeklyProductSale.gross_profit),
            ).where(WeeklyProductSale.week_start >= TEST_PERIOD_START).group_by(WeeklyProductSale.product_id))
        }
        check_diagnostics(rows, run.payload, sales)
        session.execute(insert(IE2ProductDiagnostic).values(
            [{"run_id": run.run_id, **row} for row in rows]
        ).on_conflict_do_nothing())
        return str(run.run_id)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("products", type=Path, help="step4_products.csv")
    print(publish(parser.parse_args().products))
