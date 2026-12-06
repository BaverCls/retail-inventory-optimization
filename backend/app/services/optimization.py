"""Run and persist a Greedy and Dynamic Programming assortment comparison."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import DatabaseConfigurationError
from app.db.session import get_engine
from app.integrations.assortment import forecast_candidates
from app.models.forecast import ForecastRun
from app.models.optimization import (
    OptimizationCandidate, OptimizationResult, OptimizationRun, OptimizationSelection,
)
from app.models.retail import Product
from app.optimization import KnapsackInput, OptimizationInputError, compare
from app.schemas.optimization import (
    MANIFEST, CandidateRead, ExplicitInputs, ForecastDemoInputs, InputManifest, OptimizationDetail,
    Provenance, Source,
)
from app.services.optimization_reads import run_detail

logger = logging.getLogger(__name__)
IMPLEMENTATION_VERSION = 1
DEMO_PROVENANCE = Provenance(
    candidate_policy="Products assigned a slot at the final recorded visit with a complete preferred-model future series",
    contribution=Source(
        kind="model_generated",
        description="Sum of the saved preferred model's weekly sales estimates across the run horizon",
    ),
    capacity_requirement=Source(
        kind="derived",
        description="Count of the product's assigned slots at the final recorded visit, used as a planning proxy",
    ),
    total_capacity=Source(
        kind="assumed",
        description="Manifest budget in recorded slot positions for the provisional comparison",
    ),
)


def _explicit_candidates(session: Session, manifest: ExplicitInputs) -> list[CandidateRead]:
    if not manifest.candidates:
        return []
    product_ids = {candidate.product_id for candidate in manifest.candidates}
    names = dict(session.execute(
        select(Product.product_id, Product.name).where(Product.product_id.in_(product_ids)),
    ).all())
    if missing := sorted(product_ids - names.keys()):
        raise OptimizationInputError(f"Unknown catalog product IDs: {', '.join(map(str, missing))}")
    return [
        CandidateRead(**candidate.model_dump(), product_name=names[candidate.product_id], forecast_model=None)
        for candidate in manifest.candidates
    ]


def run_optimization(
    engine: Engine, manifest: InputManifest, *, forecast_run_id: UUID | None = None,
) -> OptimizationDetail:
    run_id = uuid4()
    with Session(engine) as session, session.begin():
        if engine.dialect.name == "postgresql":
            # Use the same snapshot lock as forecasting while resolving canonical inputs.
            session.execute(text("LOCK TABLE products IN SHARE MODE"))
        source = session.get(ForecastRun, forecast_run_id) if forecast_run_id else None
        if forecast_run_id is not None and source is None:
            raise OptimizationInputError("Source forecast run does not exist")

        visit, exclusions = None, []
        if isinstance(manifest, ForecastDemoInputs):
            if source is None:
                raise OptimizationInputError("Forecast demo requires --forecast-run")
            visit, candidates, exclusions = forecast_candidates(session, source)
            if not candidates:
                reasons = ", ".join(sorted({item.reason for item in exclusions})) or "no slot assignments"
                raise OptimizationInputError(f"No usable candidates for the forecast demo ({reasons})")
            provenance = DEMO_PROVENANCE
            capacity_unit = "recorded_slot_positions"
            contribution_unit = "forecast_sales_units"
            approval_status, approval_reference = "provisional", None
        else:
            provenance = manifest.provenance
            if source is None and any(item.kind == "model_generated" for item in (
                provenance.contribution, provenance.capacity_requirement, provenance.total_capacity,
            )):
                raise OptimizationInputError("Model-generated inputs require a source forecast run")
            candidates = _explicit_candidates(session, manifest)
            capacity_unit, contribution_unit = manifest.capacity_unit, manifest.contribution_unit
            approval_status, approval_reference = manifest.approval_status, manifest.approval_reference

        problem = KnapsackInput(total_capacity=manifest.total_capacity, candidates=tuple(candidates))
        comparison = compare(problem)
        warnings = []
        if approval_status == "provisional":
            warnings.append("Provisional inputs are for demonstration and require IE-2 review.")
        if exclusions:
            warnings.append(f"{len(exclusions)} products at the final visit have unavailable forecast inputs.")
        if any(candidate.contribution <= 0 for candidate in candidates):
            warnings.append("Candidates with zero or negative contributions are excluded from selection.")
        session.execute(OptimizationRun.__table__.insert(), {
            "run_id": run_id,
            "created_at": datetime.now(timezone.utc),
            "implementation_version": IMPLEMENTATION_VERSION,
            "mode": manifest.mode,
            "approval_status": approval_status,
            "approval_reference": approval_reference,
            "provenance": provenance.model_dump(mode="json"),
            "forecast_run_id": forecast_run_id,
            "source_visit_id": visit.visit_id if visit is not None else None,
            "source_visited_at": visit.visited_at if visit is not None else None,
            "total_capacity": problem.total_capacity,
            "capacity_unit": capacity_unit,
            "contribution_unit": contribution_unit,
            "candidate_count": len(candidates),
            "excluded_count": len(exclusions),
            "exclusions": [item.model_dump(mode="json") for item in exclusions],
            "warnings": warnings,
            "objective_difference": comparison.objective_difference,
            "relative_objective_gap": comparison.relative_objective_gap,
        })
        if candidates:
            session.execute(OptimizationCandidate.__table__.insert(), [
                dict(candidate.model_dump(), run_id=run_id) for candidate in candidates
            ])
        result_rows, selections = [], []
        for result in (comparison.greedy, comparison.dynamic_programming):
            row = asdict(result)
            product_ids = row.pop("selected_product_ids")
            result_rows.append(dict(row, run_id=run_id, selected_count=result.selected_count))
            selections.extend(
                dict(run_id=run_id, algorithm=result.algorithm, product_id=product_id)
                for product_id in product_ids
            )
        session.execute(OptimizationResult.__table__.insert(), result_rows)
        if selections:
            session.execute(OptimizationSelection.__table__.insert(), selections)
        detail = run_detail(session, run_id)
        if detail is None:
            raise RuntimeError("Optimization run was not saved")
    return detail


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Path to a JSON input manifest")
    parser.add_argument("--forecast-run", type=UUID, help="UUID of a saved source forecast run")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        manifest = MANIFEST.validate_json(args.input.read_bytes())
        run = run_optimization(get_engine(), manifest, forecast_run_id=args.forecast_run)
    except ValidationError as exc:
        for error in exc.errors(include_input=False, include_url=False, include_context=False):
            logger.error("%s %s", ".".join(map(str, error["loc"])), error["msg"])
        return 1
    except (OSError, DatabaseConfigurationError, OptimizationInputError) as exc:
        logger.error("%s", exc)
        return 1
    except SQLAlchemyError as exc:
        logger.error("Optimization was not saved (%s). Check database configuration and migrations.",
                     type(exc).__name__)
        return 1

    summary = run.model_dump(
        mode="json",
        include={
            "run_id", "mode", "approval_status", "approval_reference", "provenance", "source_forecast_run",
            "source_visit_id", "total_capacity", "capacity_unit", "candidate_count", "excluded_count",
            "objective_difference", "relative_objective_gap", "warnings", "results",
        },
    )
    for result in summary["results"]:
        result.pop("selected_product_ids")
    summary["persistence"] = "committed"
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
