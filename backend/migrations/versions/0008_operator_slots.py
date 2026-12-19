"""Show the operator's slots beside the planned slots in the Analyst's plans view."""

from alembic import op

revision = "0008_operator_slots"
down_revision = "0007_analyst_diagnostics"
branch_labels = None
depends_on = None

COLUMNS = """
    SELECT (s->>'visits_per_week')::integer AS visits_per_week,
           (p->>'product_id')::integer AS product_id, p->>'name' AS name,
           (p->>'dp_slots')::integer AS dp_slots, (p->>'greedy_slots')::integer AS greedy_slots,
           (p->>'reorder_point')::integer AS reorder_point, (p->>'target_stock')::integer AS target_stock
"""
SOURCE = """
    FROM (SELECT payload FROM public.ie2_runs ORDER BY created_at DESC, run_id DESC LIMIT 1) r
    CROSS JOIN LATERAL json_array_elements(r.payload->'schedules') s
    CROSS JOIN LATERAL json_array_elements(s->'products') p
"""


def upgrade():
    op.execute(f"""
        CREATE OR REPLACE VIEW retail_reporting.plans AS
        {COLUMNS}, (p->>'observed_slots')::integer AS operator_slots {SOURCE}
    """)


def downgrade():
    op.execute("DROP VIEW retail_reporting.plans")
    op.execute(f"CREATE VIEW retail_reporting.plans AS {COLUMNS} {SOURCE}")
    op.execute("REVOKE ALL ON retail_reporting.plans FROM PUBLIC")
    op.execute("GRANT SELECT ON retail_reporting.plans TO retail_analyst_reader")
