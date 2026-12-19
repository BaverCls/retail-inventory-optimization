"""Expose IE-2 product diagnostics and the operator baseline to the Analyst."""

import sqlalchemy as sa
from alembic import op

revision = "0007_analyst_diagnostics"
down_revision = "0006_final_planning"
branch_labels = None
depends_on = None

POLICIES = """
    SELECT (s->>'visits_per_week')::integer AS visits_per_week,
           (s->'performance'->>'visits')::integer AS visits,
           (s->'performance'->>'refills')::integer AS refills,
           (s->'performance'->>'fill_rate')::double precision AS fill_rate,
           (s->'performance'->>'lost_sales')::double precision AS lost_sales,
           (s->'performance'->>'net_contribution')::double precision AS net_contribution
"""
LATEST = "(SELECT payload FROM public.ie2_runs ORDER BY created_at DESC, run_id DESC LIMIT 1) r"
SCHEDULES = f"FROM {LATEST} CROSS JOIN LATERAL json_array_elements(r.payload->'schedules') s"


def upgrade():
    op.create_table(
        "ie2_product_diagnostics",
        sa.Column("run_id", sa.Uuid(), sa.ForeignKey("ie2_runs.run_id"), primary_key=True),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey(
            "products.product_id", deferrable=True, initially="DEFERRED"), primary_key=True, autoincrement=False),
        sa.Column("abc_class", sa.Text(), nullable=False),
        sa.Column("abc_class_test_period", sa.Text(), nullable=False),
        sa.Column("units_sold", sa.Integer(), nullable=False),
        sa.Column("units_per_visit", sa.Double(), nullable=False),
        sa.Column("gross_profit", sa.Double(), nullable=False),
        sa.Column("gross_profit_share", sa.Double(), nullable=False),
        sa.Column("longest_zero_sale_weeks", sa.Integer(), nullable=False),
        sa.Column("weeks_of_cover", sa.Double(), nullable=True),
        sa.Column("slow_moving", sa.Boolean(), nullable=False),
        sa.Column("dead_stock", sa.Boolean(), nullable=False),
        sa.Column("dead_units_end", sa.Double(), nullable=False),
        sa.Column("dead_value_end", sa.Double(), nullable=False),
    )
    op.execute(f"""
        ALTER TABLE public.ie2_product_diagnostics ENABLE ROW LEVEL SECURITY;
        REVOKE ALL ON public.ie2_product_diagnostics FROM PUBLIC;
        DO $access$
        DECLARE client name;
        BEGIN
            FOR client IN SELECT rolname FROM pg_roles WHERE rolname IN ('anon','authenticated')
            LOOP
                EXECUTE format('REVOKE ALL ON public.ie2_product_diagnostics FROM %I', client);
                IF has_table_privilege(client, 'public.ie2_product_diagnostics', 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') THEN
                    RAISE EXCEPTION 'A client role still has direct access to IE-2 diagnostics';
                END IF;
            END LOOP;
        END $access$;
        CREATE VIEW retail_reporting.diagnostics AS
          SELECT d.product_id, p.name, d.abc_class, d.abc_class_test_period, d.units_sold, d.units_per_visit,
                 d.gross_profit, d.gross_profit_share, d.longest_zero_sale_weeks, d.weeks_of_cover,
                 d.slow_moving::integer AS slow_moving, d.dead_stock::integer AS dead_stock,
                 d.dead_units_end, d.dead_value_end
          FROM public.ie2_product_diagnostics d JOIN public.products p USING (product_id)
          WHERE d.run_id = (SELECT run_id FROM public.ie2_runs ORDER BY created_at DESC, run_id DESC LIMIT 1);
        CREATE OR REPLACE VIEW retail_reporting.policies AS
          {POLICIES}, 'IE-2 policy'::text AS policy {SCHEDULES}
          UNION ALL
          SELECT NULL, (r.payload->'baseline'->>'visits')::integer, (r.payload->'baseline'->>'refills')::integer,
                 (r.payload->'baseline'->>'fill_rate')::double precision,
                 (r.payload->'baseline'->>'lost_sales')::double precision,
                 (r.payload->'baseline'->>'net_contribution')::double precision, 'operator baseline'
          FROM {LATEST};
        REVOKE ALL ON ALL TABLES IN SCHEMA retail_reporting FROM PUBLIC;
        GRANT SELECT ON ALL TABLES IN SCHEMA retail_reporting TO retail_analyst_reader;
    """)


def downgrade():
    op.execute(f"""
        DROP VIEW retail_reporting.diagnostics;
        DROP VIEW retail_reporting.policies;
        CREATE VIEW retail_reporting.policies AS {POLICIES} {SCHEDULES};
        GRANT SELECT ON retail_reporting.policies TO retail_analyst_reader;
    """)
    op.drop_table("ie2_product_diagnostics")
