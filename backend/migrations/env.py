"""Use the backend configuration for online and offline migrations."""

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import database_url
from app.models import forecast as _forecast
from app.models import optimization as _optimization
from app.models import historical_forecast as _historical_forecast
from app.models import ie2 as _ie2
from app.models.retail import Base

target_metadata = Base.metadata

if context.is_offline_mode():
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(database_url(), poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
