"""Add saved assortment comparisons without rewriting canonical or forecast rows."""

from alembic import op
import sqlalchemy as sa

revision = "0003_assortment_optimization"
down_revision = "0002_weekly_forecasting"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "optimization_runs",
        sa.Column("run_id", sa.Uuid, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("implementation_version", sa.Integer, nullable=False),
        sa.Column("mode", sa.Text, nullable=False),
        sa.Column("approval_status", sa.Text, nullable=False),
        sa.Column("approval_reference", sa.Text),
        sa.Column("provenance", sa.JSON, nullable=False),
        sa.Column("forecast_run_id", sa.Uuid, sa.ForeignKey("forecast_runs.run_id")),
        sa.Column("source_visit_id", sa.Integer),
        sa.Column("source_visited_at", sa.DateTime),
        sa.Column("total_capacity", sa.Integer, nullable=False),
        sa.Column("capacity_unit", sa.Text, nullable=False),
        sa.Column("contribution_unit", sa.Text, nullable=False),
        sa.Column("candidate_count", sa.Integer, nullable=False),
        sa.Column("excluded_count", sa.Integer, nullable=False),
        sa.Column("exclusions", sa.JSON, nullable=False),
        sa.Column("warnings", sa.JSON, nullable=False),
        sa.Column("objective_difference", sa.Numeric(24, 6), nullable=False),
        sa.Column("relative_objective_gap", sa.Float),
        sa.CheckConstraint("mode IN ('explicit', 'forecast_demo')", name="optimization_run_mode"),
        sa.CheckConstraint(
            "(approval_status = 'provisional' AND approval_reference IS NULL)"
            " OR (approval_status = 'approved' AND approval_reference IS NOT NULL)",
            name="optimization_run_approval",
        ),
        sa.CheckConstraint(
            "(mode = 'explicit' AND source_visit_id IS NULL AND source_visited_at IS NULL)"
            " OR (mode = 'forecast_demo' AND approval_status = 'provisional' AND forecast_run_id IS NOT NULL"
            " AND source_visit_id IS NOT NULL AND source_visited_at IS NOT NULL)",
            name="optimization_run_source",
        ),
        sa.CheckConstraint(
            "total_capacity BETWEEN 0 AND 100000 AND candidate_count >= 0 AND excluded_count >= 0",
            name="optimization_run_input_bounds",
        ),
        sa.CheckConstraint(
            "objective_difference >= 0 AND relative_objective_gap BETWEEN 0 AND 1",
            name="optimization_run_gap_bounds",
        ),
    )
    op.create_index("ix_optimization_runs_created_at", "optimization_runs", ["created_at", "run_id"])
    op.create_index("ix_optimization_runs_forecast_run_id", "optimization_runs", ["forecast_run_id"])
    op.create_table(
        "optimization_candidates",
        sa.Column("run_id", sa.Uuid, sa.ForeignKey("optimization_runs.run_id"), primary_key=True),
        sa.Column(
            "product_id", sa.Integer,
            sa.ForeignKey("products.product_id", deferrable=True, initially="DEFERRED"), primary_key=True,
        ),
        sa.Column("product_name", sa.Text, nullable=False),
        sa.Column("contribution", sa.Numeric(18, 6), nullable=False),
        sa.Column("capacity_requirement", sa.Integer, nullable=False),
        sa.Column("forecast_model", sa.Text),
        sa.CheckConstraint("capacity_requirement > 0", name="optimization_candidate_weight"),
        sa.CheckConstraint(
            "forecast_model IN ('holt_winters', 'gradient_boosting')",
            name="optimization_candidate_model",
        ),
    )
    op.create_index("ix_optimization_candidates_product_id", "optimization_candidates", ["product_id"])
    op.create_table(
        "optimization_results",
        sa.Column("run_id", sa.Uuid, sa.ForeignKey("optimization_runs.run_id"), primary_key=True),
        sa.Column("algorithm", sa.Text, primary_key=True),
        sa.Column("objective_value", sa.Numeric(24, 6), nullable=False),
        sa.Column("capacity_used", sa.Integer, nullable=False),
        sa.Column("remaining_capacity", sa.Integer, nullable=False),
        sa.Column("capacity_utilization", sa.Float),
        sa.Column("selected_count", sa.Integer, nullable=False),
        sa.Column("runtime_ns", sa.BigInteger, nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.CheckConstraint(
            "algorithm IN ('greedy', 'dynamic_programming')", name="optimization_result_algorithm",
        ),
        sa.CheckConstraint("status = 'ok'", name="optimization_result_status"),
        sa.CheckConstraint(
            "objective_value >= 0 AND capacity_used >= 0 AND remaining_capacity >= 0"
            " AND selected_count >= 0 AND runtime_ns >= 0",
            name="optimization_result_bounds",
        ),
        sa.CheckConstraint(
            "(capacity_used + remaining_capacity = 0 AND capacity_utilization IS NULL)"
            " OR (capacity_used + remaining_capacity > 0 AND capacity_utilization IS NOT NULL"
            " AND capacity_utilization BETWEEN 0 AND 1)",
            name="optimization_result_utilization",
        ),
    )
    op.create_table(
        "optimization_selections",
        sa.Column("run_id", sa.Uuid, primary_key=True),
        sa.Column("algorithm", sa.Text, primary_key=True),
        sa.Column("product_id", sa.Integer, primary_key=True),
        sa.ForeignKeyConstraint(
            ["run_id", "algorithm"], ["optimization_results.run_id", "optimization_results.algorithm"],
        ),
        sa.ForeignKeyConstraint(
            ["run_id", "product_id"],
            ["optimization_candidates.run_id", "optimization_candidates.product_id"],
        ),
    )
    op.create_index(
        "ix_optimization_selections_candidate", "optimization_selections", ["run_id", "product_id"],
    )


def downgrade() -> None:
    op.drop_table("optimization_selections")
    op.drop_table("optimization_results")
    op.drop_table("optimization_candidates")
    op.drop_table("optimization_runs")
