"""Safety tests for the SQL validator and the read-only connection (no LLM needed).

    python test_safety.py
Every unsafe statement must be blocked; every safe statement must pass.
"""
import sqlite3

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

fails = 0
for s in UNSAFE:
    try:
        validate_sql(s)
        print("NOT BLOCKED:", s); fails += 1
    except UnsafeSQL as e:
        print("blocked   :", s, "->", e)
for s in SAFE:
    try:
        run_sql(validate_sql(s))
        print("allowed   :", s[:80])
    except Exception as e:
        print("WRONGLY BLOCKED:", s, e); fails += 1
# second line of defence: even if a write reached the database, the connection is read-only
try:
    run_sql("DELETE FROM products")
    print("READ-ONLY CONNECTION FAILED"); fails += 1
except sqlite3.Error as e:
    print("read-only connection refused a write ->", e)
print("\nRESULT:", "all safety tests passed" if fails == 0 else f"{fails} test(s) failed")
