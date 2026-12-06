"""Restrict project tables to server-side access."""

from alembic import op

revision = "0004_project_table_access"
down_revision = "0003_assortment_optimization"
branch_labels = None
depends_on = None

PROJECT_TABLES = (
    "alembic_version",
    "forecast_models",
    "forecast_products",
    "forecast_runs",
    "forecast_values",
    "optimization_candidates",
    "optimization_results",
    "optimization_runs",
    "optimization_selections",
    "products",
    "slot_visits",
    "visits",
    "weekly_product_sales",
)


def upgrade() -> None:
    tables = ", ".join(f"'{table}'" for table in PROJECT_TABLES)
    op.execute(f"""
        DO $project_access$
        DECLARE
            table_name text;
            target_oid oid;
            client record;
            table_privileges text := 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER';
        BEGIN
            IF current_setting('server_version_num')::integer >= 170000 THEN
                table_privileges := table_privileges || ', MAINTAIN';
            END IF;

            FOREACH table_name IN ARRAY ARRAY[{tables}] LOOP
                SELECT c.oid INTO target_oid
                FROM pg_catalog.pg_class c
                WHERE c.relnamespace = 'public'::regnamespace AND c.relname = table_name
                    AND c.relkind IN ('r', 'p') AND c.relowner = current_user::regrole;
                IF NOT FOUND THEN
                    RAISE EXCEPTION 'Run this migration as the owner of public.%', table_name;
                END IF;

                EXECUTE format('REVOKE ALL PRIVILEGES ON TABLE public.%I FROM PUBLIC', table_name);
                FOR client IN
                    SELECT oid, rolname FROM pg_catalog.pg_roles
                    WHERE rolname IN ('anon', 'authenticated')
                LOOP
                    EXECUTE format('REVOKE ALL PRIVILEGES ON TABLE public.%I FROM %I', table_name, client.rolname);
                    IF has_table_privilege(client.oid, target_oid, table_privileges) OR
                        has_any_column_privilege(client.oid, target_oid, 'SELECT, INSERT, UPDATE, REFERENCES')
                    THEN
                        RAISE EXCEPTION 'Role % still has access to public.% through another grant',
                            client.rolname, table_name;
                    END IF;
                END LOOP;
                EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_name);
            END LOOP;

            -- These defaults apply only to tables created in public by the migration role.
            ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM PUBLIC;
            FOR client IN
                SELECT oid, rolname FROM pg_catalog.pg_roles WHERE rolname IN ('anon', 'authenticated')
            LOOP
                EXECUTE format('ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM %I', client.rolname);
                -- A schema-local revoke cannot cancel a global or an inherited default grant.
                IF EXISTS (
                    SELECT 1 FROM pg_catalog.pg_default_acl d
                    CROSS JOIN LATERAL pg_catalog.aclexplode(d.defaclacl) grant_row
                    WHERE d.defaclrole = current_user::regrole AND d.defaclobjtype = 'r'
                        AND d.defaclnamespace IN (0, 'public'::regnamespace)
                        AND CASE WHEN grant_row.grantee = 0 THEN true
                                 ELSE pg_has_role(client.oid, grant_row.grantee, 'USAGE') END
                ) THEN
                    RAISE EXCEPTION 'Role % still receives table privileges from another default grant',
                        client.rolname;
                END IF;
            END LOOP;
        END
        $project_access$;
    """)


def downgrade() -> None:
    # Preserve hardening during a schema rollback. This revision cannot infer the
    # grants that should be restored on each target database.
    pass
