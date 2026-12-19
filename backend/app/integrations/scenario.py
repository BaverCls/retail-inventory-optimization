"""Read the saved what-if results of the scenario engine (CEN-2).

The engine in modules/scenario-engine writes its results as files; this adapter
only reads them. It runs no simulation and needs no database. The files are the
public output of the engine (scenario_results.json and scenario_products.csv,
see modules/scenario-engine/ROADMAP.md); nothing from the engine is imported.

The directory is SCENARIO_RESULTS_DIR, or the Report No. 5 output by default.
"""

import csv
import json
import math
import os
from pathlib import Path

DEFAULT_RESULTS_DIR = Path(__file__).resolve().parents[3] / "modules" / "scenario-engine" / "outputs" / "report5"
RESULTS_FILE = "scenario_results.json"
PRODUCTS_FILE = "scenario_products.csv"
INTEGER_COLUMNS = {"product_id", "slots", "shelf_units"}


class ScenarioResultsUnavailable(RuntimeError):
    """The saved scenario results are missing or unreadable."""


def results_dir() -> Path:
    value = os.environ.get("SCENARIO_RESULTS_DIR")
    return Path(value) if value else DEFAULT_RESULTS_DIR


def load_results(directory: Path | None = None) -> dict:
    """Saved results with each scenario's KPIs attached to the scenario."""
    path = (directory or results_dir()) / RESULTS_FILE
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        kpis: dict[str, dict] = {}
        for row in raw.pop("kpis"):
            kpis.setdefault(row["scenario_id"], {})[row["kpi"]] = {
                "mean": _number(row["mean"]),
                "ci_low": _number(row["ci_low"]),
                "ci_high": _number(row["ci_high"]),
                "unit": row["unit"],
            }
        for scenario in raw["scenarios"]:
            scenario["kpis"] = kpis.get(scenario["scenario_id"], {})
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ScenarioResultsUnavailable(f"cannot read {path.name}") from exc
    return raw


def load_products(scenario_id: str, directory: Path | None = None) -> list[dict]:
    """Per-product means of one scenario, in file order."""
    path = (directory or results_dir()) / PRODUCTS_FILE
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            products = [
                {key: _cell(key, value) for key, value in row.items() if key != "scenario_id"}
                for row in csv.DictReader(handle)
                if row["scenario_id"] == scenario_id
            ]
        if not products:
            raise ValueError("no product rows for the saved scenario")
        return products
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ScenarioResultsUnavailable(f"cannot read {path.name}") from exc


def _number(value) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _cell(key: str, value: str):
    if key == "name":
        return value
    if key in INTEGER_COLUMNS:
        return int(float(value))
    return _number(value) if value != "" else None
