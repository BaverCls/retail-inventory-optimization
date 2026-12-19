"""Database description given to the LLM (prompt engineering).

Every table and column the analyst may use is listed here with its meaning, unit and data type
(observed / derived / scenario). The SQL validator only allows the tables in ALLOWED_TABLES.
"""

TABLES = {
    "products": ("Observed. Product catalogue of vending machine 9561 (49 products, 2006-2009).", {
        "product_id": "integer key", "product_name": "text", "category": "text, e.g. SaltySnack, Candy, Pastry",
        "manufacturer": "text", "first_seen": "date YYYY-MM-DD", "last_seen": "date YYYY-MM-DD",
        "visits_on_shelf": "number of operator visits with the product on the shelf",
        "total_units_sold": "units sold 2006-2009", "median_price": "source currency units per unit", "median_unit_cost": "source currency units per unit"}),
    "visits": ("Observed. One row per operator visit (781 visits, 2006-01-03 .. 2009-02-20).", {
        "visit_id": "integer key", "visited_at": "timestamp 'YYYY-MM-DD HH:MM:SS'", "year": "integer",
        "days_since_previous_visit": "days", "units_sold": "units sold since the previous visit",
        "revenue": "source currency units since the previous visit", "is_test_period": "1 if the visit is in the 13-week test period"}),
    "slot_visits": ("Observed. One row per visit and slot (26,333 rows). Sales are counted at the visit that follows them.", {
        "visit_id": "references visits", "visited_at": "timestamp", "week_start": "Monday of the visit week, YYYY-MM-DD",
        "slot_id": "text, e.g. T1-C1", "product_id": "references products",
        "slot_capacity_recorded": "units, recorded (nominal) capacity", "par_level": "units, recorded refill target",
        "stock_on_arrival": "units found when the operator arrived", "units_added": "units put in at the visit",
        "units_removed": "units taken out", "units_spoiled": "units spoiled", "stock_after_visit": "units after the visit",
        "units_sold": "units sold since the previous visit", "unit_price": "source currency units", "unit_cost": "source currency units",
        "revenue": "source currency units", "gross_profit": "source currency units", "empty_on_arrival": "1 if the slot was empty on arrival",
        "product_changed_in_slot": "1 if a different product was put into the slot",
        "quality_flag": "text, empty if no data-quality issue", "is_test_period": "1 if in the test period"}),
    "weekly_product_sales": ("Derived from slot_visits. One row per product and week.", {
        "week_start": "Monday, YYYY-MM-DD", "product_id": "references products", "units_sold": "units",
        "revenue": "source currency units", "gross_profit": "source currency units", "empty_slot_visits": "slot-visits found empty that week",
        "is_test_period": "1 if in the test period"}),
    "ie2_product_parameters": ("IE-2 model results. One row per product of the test-period assortment (25 products).", {
        "product_id": "references products", "product_name": "text",
        "abc_class": "A/B/C long-run class used for service targets", "abc_class_test_period": "A/B/C by test-period gross profit",
        "forecast_units_per_week": "IE-1 demand forecast", "forecast_sd_per_week": "IE-1 forecast standard deviation",
        "unit_margin": "source currency units per unit", "unit_cost": "source currency units per unit",
        "slot_capacity_recorded": "units per slot (recorded)", "slot_capacity_physical": "units per slot (observed physical)",
        "slots_operator": "slots the operator gave the product",
        "slots_dp_actual_visits": "slots in the DP allocation at the operator's visit rate (2.85 visits/week)",
        "slots_dp_3_per_week": "slots in the DP allocation for 3 visits/week",
        "slots_dp_2_per_week": "slots in the DP allocation for 2 visits/week (recommended policy)",
        "slots_dp_1_per_week": "slots in the DP allocation for 1 visit/week (0 = product removed)",
        "order_up_to_level_2_per_week": "S of the recommended (R,s,S) policy, units",
        "reorder_level_2_per_week": "s of the recommended (R,s,S) policy, units",
        "operator_reorder_level": "fitted operator rule: refills when stock <= this, units",
        "operator_order_up_to_level": "fitted operator rule: refills up to about this, units",
        "operator_rule_accuracy": "share of 2008 operator decisions the fitted rule reproduces",
        "test_units_sold": "units sold in the test period", "test_gross_profit": "source currency units in the test period"}),
    "ie2_scenarios": ("IE-2 simulation results. One row per simulated scenario over the 13-week test period.", {
        "scenario_name": "text key", "scenario_group": "text: S (operator's actual visits), F (fixed weekly schedule), "
        "T (telemetry trigger), N (recorded capacity), M (higher demand)",
        "visit_schedule": "text, e.g. '2/wk Mon-Thu', '1/wk Mon', 'actual operator visits (2.85/wk)'",
        "slot_allocation": "text: operator, DP, DP (2/wk)", "refill_policy": "text, e.g. '(R,s,S), ABC service targets'",
        "slot_capacity": "text: physical, recorded, observed, fitted S_op", "demand_multiplier": "1.0, 1.6 or 2.0",
        "demand_units": "units", "units_sold": "units", "units_lost": "units lost to stock-outs",
        "fill_rate": "units_sold / demand_units, between 0 and 1", "gross_profit": "source currency units", "lost_gross_profit": "source currency units",
        "visits": "count", "product_refills": "count of product-visits with units added", "units_added": "units",
        "average_stock_units": "units", "holding_cost": "source currency units",
        "net_contribution_k5": "source currency units, assumed visit cost 5", "net_contribution_k10": "source currency units, assumed visit cost 10 (base case)",
        "net_contribution_k20": "source currency units, assumed visit cost 20",
        "is_operator_baseline": "1 for the operator's actual policy (baseline)",
        "is_recommended_policy": "1 for the recommended policy (2 visits/week, DP slots, (R,s,S))"}),
    "ie2_product_results": ("IE-2 simulation results per scenario and product.", {
        "scenario_name": "references ie2_scenarios", "product_id": "references products", "product_name": "text",
        "units_sold": "units", "units_lost": "units", "lost_gross_profit": "source currency units", "average_stock_units": "units"}),
    "ie2_pareto_dead_stock": ("IE-2 diagnostics for the test period: Pareto (ABC), slow movers and dead stock.", {
        "pareto_rank": "1 = highest test-period gross profit", "product_id": "references products", "product_name": "text",
        "abc_class": "long-run class", "abc_class_test_period": "class by test-period gross profit",
        "abc_class_pre_test_13wk": "class in the 13 weeks before the test", "test_units_sold": "units",
        "units_per_week": "units", "units_per_visit": "units", "test_gross_profit": "source currency units",
        "gross_profit_share": "0-1", "cumulative_gross_profit_share": "0-1",
        "longest_zero_sale_run_weeks": "weeks", "avg_stock_operator": "units",
        "weeks_of_cover_operator": "weeks (NULL if no sales)", "avg_stock_recommended_2wk": "units",
        "weeks_of_cover_recommended_2wk": "weeks (NULL if no sales)",
        "slow_moving": "1 if fewer than 1 unit sold per operator visit", "dead_stock": "1 if dead stock",
        "dead_by_cover": "1 if weeks of cover > 13", "dead_by_zero_sale_run": "1 if no sale for 4+ consecutive weeks",
        "final_shelf_stock": "units at the end of the test period",
        "dead_units_end": "units not expected to sell in the next 13 weeks", "dead_value_end_usd": "source currency units at unit cost",
        "spoiled_units_test": "units", "stock_capital_operator_usd": "source currency units", "stock_capital_recommended_usd": "source currency units"}),
}

ALLOWED_TABLES = set(TABLES)

FACTS = """Context:
- Data: one snack vending machine (id 9561), visits 2006-01-03 .. 2009-02-20. The workbook does not specify its currency. Legacy _usd field names are not evidence of a currency.
- "Test period" = the 13 weeks 2008-11-24 .. 2009-02-20 (37 operator visits). The IE-2 results cover this period.
- "Now" / "latest" means the end of the data (2009-02-20). "Last month" means 2009-01-21 .. 2009-02-20.
- The operator's historical replay is the modelled baseline (ie2_scenarios.is_operator_baseline = 1).
- The IE-2 report's proposed scenario uses 2 visits per week with DP slots and (R,s,S) (ie2_scenarios.is_recommended_policy = 1).
- Base-case cost figure is net_contribution_k10. Demand multiplier 1.0 uses demand reconstructed from the test period. Sales are observed, while unsatisfied demand is estimated.
- Lost sales per product under the operator's policy: ie2_product_results with scenario_name = 'S0 operator (historical replay)'."""


def schema_text():
    out = []
    for t, (desc, cols) in TABLES.items():
        out.append(f"TABLE {t}: {desc}")
        for c, d in cols.items():
            out.append(f"  - {c}: {d}")
    return "\n".join(out)
