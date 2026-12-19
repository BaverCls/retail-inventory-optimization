"""Prepare a separate IE-2 replay from a saved Report 4 API handoff."""

import argparse
import csv
import io
import json
import math
from hashlib import sha256
from pathlib import Path
from uuid import UUID

REFERENCE = Path(__file__).with_name("assort.csv")


def prepare_handoff(handoff_path: Path, output_dir: Path) -> None:
    """Refresh forecast and uncertainty, retaining the other submitted IE-2 inputs."""
    handoff_bytes = handoff_path.read_bytes()
    payload = json.loads(handoff_bytes)
    run_id = UUID(payload["run_id"])
    if (
        payload["planning_origin"] != "2008-11-17"
        or payload["planning_cutoff"] != "2008-11-24T00:00:00"
        or payload["planning_horizon"] != 13
        or payload["residual_ddof"] != 0
        or payload["observed_slot_count"] != 32
    ):
        raise ValueError("The forecast run does not match the submitted IE-2 experiment's dates and capacity")

    reference_bytes = REFERENCE.read_bytes()
    table = csv.DictReader(io.StringIO(reference_bytes.decode("utf-8"), newline=""))
    rows = list(table)
    products = {item["product_id"]: item for item in payload["products"]}
    if len(products) != len(payload["products"]) or products.keys() != {int(row["pid"]) for row in rows}:
        raise ValueError("The forecast run must match the submitted IE-2 product cohort")
    for row in rows:
        product = products[int(row["pid"])]
        if product["assortment_input_ready"] is not True or product["slots_observed"] != int(row["obs_slots"]):
            raise ValueError(f"Product {row['pid']} has incomplete forecast inputs or different observed slots")
        for source, target in (("forecast_week", "d_week"), ("sigma_week", "sigma_week")):
            value = product[source]
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"Product {row['pid']} has an invalid {source}")
            row[target] = value

    # A new directory protects the submitted CSV and earlier runs.
    output_dir.mkdir(parents=True, exist_ok=False)
    with (output_dir / "assort.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=table.fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    provenance = {
        "status": "experimental IE-2 replay, pending owner approval",
        "forecast_run_id": str(run_id),
        "planning_origin": payload["planning_origin"],
        "planning_cutoff": payload["planning_cutoff"],
        "planning_horizon": payload["planning_horizon"],
        "handoff_sha256": sha256(handoff_bytes).hexdigest(),
        "submitted_ie2_inputs_sha256": sha256(reference_bytes).hexdigest(),
        "refreshed_columns": ["d_week", "sigma_week"],
        "retained_columns": [field for field in table.fieldnames if field not in {"d_week", "sigma_week"}],
    }
    (output_dir / "input_provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoff", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new directory for the experimental replay")
    args = parser.parse_args()
    prepare_handoff(args.handoff, args.output)
