"""Persist IE-2 plans and restrict the Analyst to its reporting views."""

import sqlalchemy as sa
from alembic import op

revision = "0006_final_planning"
down_revision = "0005_report4_forecasting"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ie2_runs",
        sa.Column("run_id", sa.Uuid(), primary_key=True),
        sa.Column("forecast_run_id", sa.Uuid(), sa.ForeignKey("report4_runs.run_id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_sha256", sa.Text(), nullable=False, unique=True),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.execute("""
        ALTER TABLE public.ie2_runs ENABLE ROW LEVEL SECURITY;
        REVOKE ALL ON public.ie2_runs FROM PUBLIC;
        DO $setup$
        DECLARE client name;
        BEGIN
            IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'retail_analyst_reader') THEN
                CREATE ROLE retail_analyst_reader NOLOGIN NOINHERIT;
            END IF;
            IF EXISTS (
                SELECT FROM pg_roles WHERE rolname = 'retail_analyst_reader'
                AND (rolcanlogin OR rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls OR rolinherit)
            ) OR EXISTS (
                SELECT FROM pg_auth_members WHERE member = 'retail_analyst_reader'::regrole
            ) THEN
                RAISE EXCEPTION 'The existing retail_analyst_reader role is not restricted';
            END IF;
            EXECUTE format('GRANT retail_analyst_reader TO %I', current_user);
            FOR client IN SELECT rolname FROM pg_roles WHERE rolname IN ('anon','authenticated')
            LOOP
                EXECUTE format('REVOKE ALL ON public.ie2_runs FROM %I', client);
                IF has_table_privilege(client, 'public.ie2_runs', 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') THEN
                    RAISE EXCEPTION 'A client role still has direct access to IE-2 results';
                END IF;
            END LOOP;
        END $setup$;
        CREATE SCHEMA retail_reporting;
        REVOKE ALL ON SCHEMA retail_reporting FROM PUBLIC;
        CREATE VIEW retail_reporting.sales AS
          SELECT w.week_start, w.product_id, p.name, w.units_sold
          FROM public.weekly_product_sales w JOIN public.products p USING (product_id);
        CREATE VIEW retail_reporting.forecasts AS
          SELECT f.product_id, p.name, f.target_week, f.predicted_units
          FROM public.report4_planning_values f JOIN public.products p USING (product_id)
          WHERE f.run_id = (SELECT run_id FROM public.report4_runs ORDER BY created_at DESC, run_id DESC LIMIT 1);
        CREATE VIEW retail_reporting.plans AS
          SELECT (s->>'visits_per_week')::integer AS visits_per_week,
                 (p->>'product_id')::integer AS product_id, p->>'name' AS name,
                 (p->>'dp_slots')::integer AS dp_slots, (p->>'greedy_slots')::integer AS greedy_slots,
                 (p->>'reorder_point')::integer AS reorder_point, (p->>'target_stock')::integer AS target_stock
          FROM (SELECT payload FROM public.ie2_runs ORDER BY created_at DESC, run_id DESC LIMIT 1) r
          CROSS JOIN LATERAL json_array_elements(r.payload->'schedules') s
          CROSS JOIN LATERAL json_array_elements(s->'products') p;
        CREATE VIEW retail_reporting.policies AS
          SELECT (s->>'visits_per_week')::integer AS visits_per_week,
                 (s->'performance'->>'visits')::integer AS visits,
                 (s->'performance'->>'refills')::integer AS refills,
                 (s->'performance'->>'fill_rate')::double precision AS fill_rate,
                 (s->'performance'->>'lost_sales')::double precision AS lost_sales,
                 (s->'performance'->>'net_contribution')::double precision AS net_contribution
          FROM (SELECT payload FROM public.ie2_runs ORDER BY created_at DESC, run_id DESC LIMIT 1) r
          CROSS JOIN LATERAL json_array_elements(r.payload->'schedules') s;
        REVOKE ALL ON ALL TABLES IN SCHEMA retail_reporting FROM PUBLIC;
        GRANT USAGE ON SCHEMA retail_reporting TO retail_analyst_reader;
        GRANT SELECT ON ALL TABLES IN SCHEMA retail_reporting TO retail_analyst_reader;
    """)


def downgrade():
    for view in ("policies", "plans", "forecasts", "sales"):
        op.execute(f"DROP VIEW retail_reporting.{view}")
    op.execute("DROP SCHEMA retail_reporting")
    op.drop_table("ie2_runs")
