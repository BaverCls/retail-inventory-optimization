"""Persist historical Report 4 forecasts"""

from alembic import op
import sqlalchemy as sa


revision = '0005_report4_forecasting'
down_revision = '0004_project_table_access'
branch_labels = None
depends_on = None

TABLES = (
    "report4_runs", "report4_products", "report4_evaluations",
    "report4_metrics", "report4_planning_values",
)


def upgrade() -> None:
    op.create_table(
        "report4_runs",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("protocol", sa.Text(), nullable=False),
        sa.Column("pos_id", sa.Integer(), nullable=False),
        sa.Column("evaluation_start", sa.Date(), nullable=False),
        sa.Column("evaluation_end", sa.Date(), nullable=False),
        sa.Column("planning_origin", sa.Date(), nullable=False),
        sa.Column("planning_horizon", sa.Integer(), nullable=False),
        sa.Column("planning_visit_id", sa.Integer(), nullable=False),
        sa.Column("planning_visited_at", sa.DateTime(), nullable=False),
        sa.Column("planned_visits_per_week", sa.Double(), nullable=False),
        sa.Column("observed_slot_count", sa.Integer(), nullable=False),
        sa.Column("canonical_sha256", sa.Text(), nullable=False),
        sa.Column("settings", sa.JSON(), nullable=False),
        sa.Column("coverage", sa.JSON(), nullable=False),
        sa.Column("operator_baseline", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("run_id"),
    )
    op.create_table(
        "report4_metrics",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("horizon", sa.Integer(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.Column("group_key", sa.Text(), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["report4_runs.run_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("run_id", "horizon", "model", "scope", "group_key"),
    )
    op.create_table(
        "report4_products",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("product_name", sa.Text(), nullable=False),
        sa.Column("first_observed_week", sa.Date(), nullable=True),
        sa.Column("last_observed_week", sa.Date(), nullable=True),
        sa.Column("initial_training_weeks", sa.Integer(), nullable=False),
        sa.Column("observed_test_weeks", sa.Integer(), nullable=False),
        sa.Column("evaluation_eligible", sa.Boolean(), nullable=False),
        sa.Column("exclusion_reason", sa.Text(), nullable=True),
        sa.Column("abc_retrospective", sa.Text(), nullable=True),
        sa.Column("abc_training", sa.Text(), nullable=True),
        sa.Column("mase_scale", sa.Double(), nullable=True),
        sa.Column("zero_share_train", sa.Double(), nullable=True),
        sa.Column("intermittent", sa.Boolean(), nullable=True),
        sa.Column("stockout_flagged_training_week_share", sa.Double(), nullable=True),
        sa.Column("planning_candidate", sa.Boolean(), nullable=False),
        sa.Column("planning_status", sa.Text(), nullable=False),
        sa.Column("planning_reason", sa.Text(), nullable=True),
        sa.Column("requested_method", sa.Text(), nullable=True),
        sa.Column("actual_method", sa.Text(), nullable=True),
        sa.Column("forecast_week", sa.Double(), nullable=True),
        sa.Column("forecast_total", sa.Double(), nullable=True),
        sa.Column("sigma_week", sa.Double(), nullable=True),
        sa.Column("residual_count", sa.Integer(), nullable=True),
        sa.Column("slots_observed", sa.Integer(), nullable=True),
        sa.Column("slot_capacity", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("unit_cost", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("unit_margin", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("slot_observations_pre8", sa.Integer(), nullable=True),
        sa.Column("empty_slot_observations_pre8", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["product_id"], ["products.product_id"], initially="DEFERRED", deferrable=True),
        sa.ForeignKeyConstraint(["run_id"], ["report4_runs.run_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("run_id", "product_id"),
    )
    op.create_table(
        "report4_evaluations",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("horizon", sa.Integer(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("target_week", sa.Date(), nullable=False),
        sa.Column("origin_week", sa.Date(), nullable=False),
        sa.Column("actual_units", sa.Integer(), nullable=False),
        sa.Column("predicted_units", sa.Double(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("actual_method", sa.Text(), nullable=True),
        sa.Column("holt_variant", sa.Text(), nullable=True),
        sa.Column("stockout_flagged", sa.Boolean(), nullable=False),
        sa.Column("training_weeks", sa.Integer(), nullable=False),
        sa.CheckConstraint("(status IN ('ok', 'fallback') AND predicted_units IS NOT NULL AND predicted_units >= 0) OR (status IN ('failed', 'ineligible') AND predicted_units IS NULL)", name='ck_report4_evaluation_outcome'),
        sa.CheckConstraint("horizon IN (1, 4)", name="ck_report4_evaluation_horizon"),
        sa.CheckConstraint("origin_week < target_week", name="ck_report4_evaluation_origin"),
        sa.ForeignKeyConstraint(["run_id", "product_id"], ["report4_products.run_id", "report4_products.product_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("run_id", "product_id", "horizon", "model", "target_week"),
    )
    op.create_table(
        "report4_planning_values",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("target_week", sa.Date(), nullable=False),
        sa.Column("predicted_units", sa.Double(), nullable=False),
        sa.CheckConstraint("predicted_units >= 0", name="ck_report4_planning_prediction"),
        sa.ForeignKeyConstraint(["run_id", "product_id"], ["report4_products.run_id", "report4_products.product_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("run_id", "product_id", "target_week"),
    )
    tables = ", ".join(f"'{table}'" for table in TABLES)
    op.execute(f"""
        DO $report4_access$
        DECLARE
            table_name text;
            target regclass;
            client record;
            table_privileges text := 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER';
        BEGIN
            IF current_setting('server_version_num')::integer >= 170000 THEN
                table_privileges := table_privileges || ', MAINTAIN';
            END IF;
            FOREACH table_name IN ARRAY ARRAY[{tables}] LOOP
                target := format('public.%I', table_name)::regclass;
                EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC', table_name);
                FOR client IN SELECT oid, rolname FROM pg_catalog.pg_roles
                    WHERE rolname IN ('anon', 'authenticated')
                LOOP
                    EXECUTE format('REVOKE ALL ON TABLE public.%I FROM %I', table_name, client.rolname);
                    IF has_table_privilege(client.oid, target::oid, table_privileges)
                        OR has_any_column_privilege(client.oid, target::oid, 'SELECT, INSERT, UPDATE, REFERENCES')
                    THEN
                        RAISE EXCEPTION 'Role % still has access to public.%', client.rolname, table_name;
                    END IF;
                END LOOP;
                EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_name);
            END LOOP;
        END
        $report4_access$;
    """)


def downgrade() -> None:
    op.drop_table('report4_planning_values')
    op.drop_table('report4_evaluations')
    op.drop_table('report4_products')
    op.drop_table('report4_metrics')
    op.drop_table('report4_runs')
