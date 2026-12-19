from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.retail import Base


class IE2Run(Base):
    __tablename__ = "ie2_runs"

    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    forecast_run_id: Mapped[UUID] = mapped_column(ForeignKey("report4_runs.run_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_sha256: Mapped[str] = mapped_column(Text, unique=True)
    payload: Mapped[dict] = mapped_column(JSON)
