"""Database engine and request-scoped, read-only sessions."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import database_url


def use_exact_floats(connection, _record) -> None:
    """Supabase defaults to rounded float output, which would alter saved-run fingerprints."""
    connection.execute("SET extra_float_digits = 1")
    connection.commit()


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    engine = create_engine(database_url(), pool_pre_ping=True)
    event.listen(engine, "connect", use_exact_floats)
    return engine


def get_session() -> Iterator[Session]:
    # Every query in one response sees the same version of the imported dataset.
    with get_engine().connect().execution_options(
        isolation_level="REPEATABLE READ", postgresql_readonly=True
    ) as connection:
        with Session(connection) as session:
            yield session
