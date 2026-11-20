"""Create the canonical retail dataset tables."""

from alembic import op
import sqlalchemy as sa

revision = "0001_retail_dataset"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("product_id", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("category", sa.Text, nullable=False),
        sa.Column("manufacturer", sa.Text, nullable=False),
    )
    op.create_table(
        "visits",
        sa.Column("visit_id", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("pos_id", sa.Integer, nullable=False),
        sa.Column("visited_at", sa.DateTime, nullable=False),
        sa.Column("elapsed_days", sa.Integer, nullable=False),
        sa.Column("reported_sellouts", sa.Integer, nullable=False),
        sa.Column("reported_units_sold", sa.Integer, nullable=False),
        sa.Column("reported_revenue", sa.Numeric(18, 4), nullable=False),
    )
    op.create_index("ix_visits_visited_at", "visits", ["visited_at", "visit_id"])
    op.create_table(
        "slot_visits",
        sa.Column("visit_id", sa.Integer, sa.ForeignKey("visits.visit_id"), primary_key=True),
        sa.Column("slot_id", sa.Text, primary_key=True),
        sa.Column("product_id", sa.Integer, sa.ForeignKey("products.product_id"), nullable=False),
        sa.Column("tray_number", sa.Integer, nullable=False),
        sa.Column("column_number", sa.Integer, nullable=False),
        sa.Column("capacity", sa.Integer, nullable=False),
        sa.Column("par_level", sa.Integer, nullable=False),
        sa.Column("arrival_stock", sa.Integer, nullable=False),
        sa.Column("counted_arrival_stock", sa.Integer, nullable=False),
        sa.Column("units_added", sa.Integer, nullable=False),
        sa.Column("units_removed", sa.Integer, nullable=False),
        sa.Column("units_spoiled", sa.Integer, nullable=False),
        sa.Column("ending_stock", sa.Integer, nullable=False),
        sa.Column("units_sold", sa.Integer, nullable=False),
        sa.Column("unit_price", sa.Numeric(18, 4), nullable=False),
        sa.Column("unit_cost", sa.Numeric(18, 4), nullable=False),
        sa.Column("empty_on_arrival", sa.Boolean, nullable=False),
        sa.Column("product_changed", sa.Boolean, nullable=False),
        sa.Column("quality_flags", sa.Text),
    )
    op.create_index("ix_slot_visits_product_visit", "slot_visits", ["product_id", "visit_id"])
    op.create_table(
        "weekly_product_sales",
        sa.Column("product_id", sa.Integer, sa.ForeignKey("products.product_id"), primary_key=True),
        sa.Column("week_start", sa.Date, primary_key=True),
        sa.Column("units_sold", sa.Integer, nullable=False),
        sa.Column("revenue", sa.Numeric(18, 4), nullable=False),
        sa.Column("gross_profit", sa.Numeric(18, 4), nullable=False),
        sa.Column("units_spoiled", sa.Integer, nullable=False),
        sa.Column("slot_observations", sa.Integer, nullable=False),
        sa.Column("empty_on_arrival_count", sa.Integer, nullable=False),
        sa.Column("distinct_slots", sa.Integer, nullable=False),
        sa.Column("average_slot_capacity", sa.Numeric(18, 4), nullable=False),
        sa.Column("average_unit_price", sa.Numeric(18, 4), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("weekly_product_sales")
    op.drop_table("slot_visits")
    op.drop_table("visits")
    op.drop_table("products")
