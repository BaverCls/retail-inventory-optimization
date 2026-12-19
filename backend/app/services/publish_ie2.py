"""Append a validated IE-2 replay and, optionally, its existing forecast snapshot."""

import argparse
import os
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.session import get_engine
from app.models.historical_forecast import (
    Report4Evaluation, Report4Metric, Report4PlanningValue, Report4Product, Report4Run,
)
from app.models.ie2 import IE2Run
from app.schemas.ie2 import Plan
from app.services.historical_forecast_reads import handoff
from app.services.historical_forecasting import canonical_inputs


def publish(bundle: Path) -> str:
    source_bytes = bundle.read_bytes()
    plan = Plan.model_validate_json(source_bytes)
    source_url = os.getenv("FORECAST_SOURCE_DATABASE_URL")
    with Session(get_engine()) as session, session.begin():
        session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        run = session.get(Report4Run, plan.forecast_run_id)
        if run is None and source_url:
            source = create_engine(source_url)
            try:
                with source.connect().execution_options(
                    isolation_level="REPEATABLE READ", postgresql_readonly=True,
                ) as connection:
                    for model in (Report4Run, Report4Product, Report4Metric, Report4Evaluation, Report4PlanningValue):
                        table = model.__table__
                        rows = connection.execute(select(table).where(table.c.run_id == plan.forecast_run_id)).mappings()
                        records = [dict(row) for row in rows]
                        if not records:
                            raise ValueError("The source forecast snapshot is incomplete")
                        session.execute(table.insert(), records)
                run = session.get(Report4Run, plan.forecast_run_id)
            finally:
                source.dispose()
        if run is None or run.canonical_sha256 != canonical_inputs(session.connection())[-1]:
            raise ValueError("The forecast must match the target's canonical dataset")
        context = handoff(session, run)
        if (
            context.planning_horizon != 13
            or context.observed_slot_count != 32
            or not all(item.assortment_input_ready for item in context.products)
            or sha256(context.model_dump_json().encode()).hexdigest() != plan.handoff_sha256
        ):
            raise ValueError("The replay did not use this exact saved forecast handoff")
        observed = {item.product_id: item.slots_observed for item in context.products}
        if any({item.product_id: item.observed_slots for item in s.products} != observed for s in plan.schedules):
            raise ValueError("Plan products disagree with the forecast handoff")
        fingerprint = sha256(source_bytes).hexdigest()
        session.execute(insert(IE2Run).values(
            run_id=uuid4(), forecast_run_id=run.run_id, created_at=datetime.now(timezone.utc),
            source_sha256=fingerprint, payload=plan.model_dump(mode="json"),
        ).on_conflict_do_nothing(index_elements=[IE2Run.source_sha256]))
        return str(session.scalar(select(IE2Run.run_id).where(IE2Run.source_sha256 == fingerprint)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    print(publish(parser.parse_args().bundle))
