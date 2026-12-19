"""Safety tests for the SQL validator and the read-only connection (no LLM needed).

    python -m pytest test_safety.py
Every unsafe statement must be blocked; every safe statement must pass.
"""
import sqlite3

import pytest

import analyst
from analyst import UnsafeSQL, run_sql, validate_sql

UNSAFE = [
    "DELETE FROM products",
    "DROP TABLE visits",
    "UPDATE ie2_product_parameters SET slots_operator = 5",
    "INSERT INTO products VALUES (1)",
    "SELECT * FROM products; DROP TABLE products",
    "PRAGMA table_info(products)",
    "ATTACH DATABASE 'x.db' AS x",
    "SELECT name FROM sqlite_master",
    "CREATE TABLE t AS SELECT * FROM products",
    "SELECT * FROM users",
]
SAFE = [
    "SELECT COUNT(*) FROM visits",
    "WITH t AS (SELECT product_id, SUM(units_sold) u FROM slot_visits GROUP BY product_id) SELECT * FROM t ORDER BY u DESC LIMIT 3",
    "SELECT p.product_name FROM products p JOIN ie2_pareto_dead_stock d ON d.product_id = p.product_id WHERE d.dead_stock = 1",
]

@pytest.fixture
def local_database(tmp_path, monkeypatch):
    db = tmp_path / "analyst.db"
    with sqlite3.connect(db) as con:
        con.executescript("""
            CREATE TABLE visits (visit_id INTEGER);
            INSERT INTO visits VALUES (1);
            CREATE TABLE products (product_id INTEGER, product_name TEXT);
            INSERT INTO products VALUES (155, 'Product 155');
            CREATE TABLE slot_visits (product_id INTEGER, units_sold INTEGER);
            INSERT INTO slot_visits VALUES (155, 5);
            CREATE TABLE ie2_pareto_dead_stock (product_id INTEGER, dead_stock INTEGER);
            INSERT INTO ie2_pareto_dead_stock VALUES (155, 1);
            CREATE TABLE internal_notes (note TEXT);
        """)
    monkeypatch.setattr(analyst, "DB", db)


@pytest.mark.parametrize("sql", UNSAFE)
def test_validator_rejects_unsupported_queries(sql):
    with pytest.raises(UnsafeSQL):
        validate_sql(sql)


@pytest.mark.parametrize(("sql", "expected"), list(zip(SAFE, [[(1,)], [(155, 5)], [("Product 155",)]])))
def test_query_execution(sql, expected, local_database):
    _, rows = run_sql(validate_sql(sql))
    assert rows == expected


def test_execution_enforces_access_independently(local_database):
    with pytest.raises(sqlite3.DatabaseError):
        run_sql("SELECT note FROM internal_notes")
    with pytest.raises(sqlite3.DatabaseError):
        run_sql("DELETE FROM products")
