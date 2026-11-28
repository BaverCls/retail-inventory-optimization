"""Validate and atomically replace the dedicated single-machine dataset."""

import argparse
import json
import logging
from pathlib import Path
from zipfile import BadZipFile

from openpyxl.utils.exceptions import InvalidFileException
from sqlalchemy import delete, func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import DatabaseConfigurationError
from app.db.session import get_engine
from app.models.retail import Product, SlotVisit, Visit, WeeklyProductSale
from app.services.preprocessing import Dataset, prepare_dataset
from app.services.workbook import DEFAULT_SOURCE, WorkbookError, read_workbook

logger = logging.getLogger(__name__)


class DatabaseLoadError(RuntimeError):
    """The database cannot safely accept the prepared snapshot."""


def load_dataset(engine: Engine, dataset: Dataset) -> dict[str, int]:
    rows_by_table = dataset.tables
    # Saved analytical runs are independent of canonical snapshot replacement.
    tables = (Product.__table__, Visit.__table__, SlotVisit.__table__, WeeklyProductSale.__table__)
    with engine.begin() as connection:
        if connection.dialect.name == "postgresql":
            # Serialize snapshot imports while allowing existing readers to finish.
            connection.execute(text("LOCK TABLE products IN SHARE ROW EXCLUSIVE MODE"))

        pos_id = dataset.visits[0]["pos_id"]
        other_machine = select(Visit.pos_id).where(Visit.pos_id != pos_id).limit(1)
        if connection.scalar(other_machine) is not None:
            raise DatabaseLoadError("The target contains visits for a different machine")

        for table in reversed(tables):
            connection.execute(delete(table))

        counts = {}
        for table in tables:
            rows = rows_by_table[table.name]
            connection.execute(table.insert(), rows)
            count = connection.scalar(select(func.count()).select_from(table))
            if count != len(rows):
                raise DatabaseLoadError(f"{table.name}: inserted {count} rows, expected {len(rows)}")
            counts[table.name] = count
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--validate-only", action="store_true", help="Prepare data without connecting to PostgreSQL")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    try:
        workbook = read_workbook(args.source)
        logger.info("Opened reference workbook %s", args.source)
        dataset = prepare_dataset(workbook)
        summary = dataset.summary()
        logger.info("Validation passed and rows are ready: %s", summary["canonical_counts"])
        if not args.validate_only:
            summary["database_counts"] = load_dataset(get_engine(), dataset)
            logger.info("PostgreSQL load committed")
    except (
        OSError, BadZipFile, InvalidFileException, WorkbookError,
        DatabaseConfigurationError, DatabaseLoadError,
    ) as exc:
        logger.error("%s", exc)
        return 1
    except SQLAlchemyError as exc:
        logger.error("Database load failed (%s). Check configuration, reachability and migrations.",
                     type(exc).__name__)
        return 1

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
