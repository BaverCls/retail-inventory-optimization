"""Persist weekly forecasting runs, evaluation, and future values."""

from alembic import op
import sqlalchemy as sa

revision = "0002_weekly_forecasting"
down_revision = "0001_retail_dataset"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "forecast_runs",
        sa.Column("run_id", sa.Uuid, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("anchor_week", sa.Date, nullable=False),
        sa.Column("horizon_weeks", sa.Integer, nullable=False),
        sa.Column("holdout_weeks", sa.Integer, nullable=False),
        sa.Column("settings", sa.JSON, nullable=False),
    )
    op.create_table(
        "forecast_products",
        sa.Column("run_id", sa.Uuid, sa.ForeignKey("forecast_runs.run_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("product_id", sa.Integer, sa.ForeignKey("products.product_id", deferrable=True, initially="DEFERRED"), primary_key=True),
        sa.Column("present_at_final_visit", sa.Boolean, nullable=False),
        sa.Column("observed_weeks", sa.Integer, nullable=False),
        sa.Column("usable_weeks", sa.Integer, nullable=False),
        sa.Column("zero_sales_weeks", sa.Integer, nullable=False),
        sa.Column("input_sha256", sa.String(64), nullable=False),
        sa.Column("window_start", sa.Date),
        sa.Column("window_end", sa.Date),
        sa.Column("evaluation_train_end", sa.Date),
        sa.Column("test_zero_weeks", sa.Integer),
        sa.Column("mase_scale", sa.Float),
        sa.Column("preferred_model", sa.String(24)),
        sa.Column("comparison_reason", sa.String(40), nullable=False),
    )
    op.create_index("ix_forecast_products_product_run", "forecast_products", ["product_id", "run_id"])
    op.create_table(
        "forecast_models",
        sa.Column("run_id", sa.Uuid, primary_key=True),
        sa.Column("product_id", sa.Integer, primary_key=True),
        sa.Column("model", sa.String(24), primary_key=True),
        sa.Column("evaluation_status", sa.String(16), nullable=False),
        sa.Column("evaluation_reason", sa.String(40)),
        sa.Column("evaluation_config", sa.JSON),
        sa.Column("mape", sa.Float),
        sa.Column("mase", sa.Float),
        sa.Column("future_status", sa.String(16), nullable=False),
        sa.Column("future_reason", sa.String(40)),
        sa.Column("future_config", sa.JSON),
        sa.ForeignKeyConstraint(
            ["run_id", "product_id"], ["forecast_products.run_id", "forecast_products.product_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("model IN ('holt_winters', 'gradient_boosting')", name="forecast_model_kind"),
    )
    op.create_table(
        "forecast_values",
        sa.Column("run_id", sa.Uuid, primary_key=True),
        sa.Column("product_id", sa.Integer, primary_key=True),
        sa.Column("model", sa.String(24), primary_key=True),
        sa.Column("kind", sa.String(12), primary_key=True),
        sa.Column("week_start", sa.Date, primary_key=True),
        sa.Column("predicted_units", sa.Float, nullable=False),
        sa.Column("actual_units", sa.Integer),
        sa.ForeignKeyConstraint(
            ["run_id", "product_id", "model"],
            ["forecast_models.run_id", "forecast_models.product_id", "forecast_models.model"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "(kind = 'evaluation' AND actual_units IS NOT NULL AND actual_units >= 0)"
            " OR (kind = 'future' AND actual_units IS NULL)",
            name="forecast_value_kind_actual",
        ),
        sa.CheckConstraint("predicted_units >= 0", name="forecast_value_nonnegative"),
    )


def downgrade() -> None:
    op.drop_table("forecast_values")
    op.drop_table("forecast_models")
    op.drop_table("forecast_products")
    op.drop_table("forecast_runs")
