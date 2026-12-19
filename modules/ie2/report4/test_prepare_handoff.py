import csv
import json

import pytest

from prepare_handoff import REFERENCE, prepare_handoff


@pytest.fixture
def saved_handoff(tmp_path):
    with REFERENCE.open(encoding="utf-8", newline="") as handle:
        reference = list(csv.DictReader(handle))
    payload = {
        "run_id": "3f47f44b-7bc9-4f70-b57f-d5cae4b37a64",
        "planning_origin": "2008-11-17", "planning_cutoff": "2008-11-24T00:00:00",
        "planning_horizon": 13, "residual_ddof": 0, "observed_slot_count": 32,
        "products": [
            {"product_id": int(row["pid"]), "slots_observed": int(row["obs_slots"]),
             "assortment_input_ready": True, "forecast_week": 3.125, "sigma_week": 2.5}
            for row in reference
        ],
    }
    path = tmp_path / "handoff.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path, payload, reference


def test_handoff_replaces_only_forecast_columns_and_records_run(saved_handoff, tmp_path):
    path, payload, reference = saved_handoff
    out = tmp_path / "replay"
    prepare_handoff(path, out)
    with (out / "assort.csv").open(encoding="utf-8", newline="") as handle:
        actual = list(csv.DictReader(handle))
    assert actual == [{**row, "d_week": "3.125", "sigma_week": "2.5"} for row in reference]
    assert json.loads((out / "input_provenance.json").read_text())["forecast_run_id"] == payload["run_id"]
    with pytest.raises(FileExistsError):
        prepare_handoff(path, out)


def test_handoff_rejects_incomplete_forecast_before_creating_output(saved_handoff, tmp_path):
    path, payload, _ = saved_handoff
    payload["products"][0]["assortment_input_ready"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    out = tmp_path / "replay"
    with pytest.raises(ValueError, match="incomplete forecast inputs"):
        prepare_handoff(path, out)
    assert not out.exists()
