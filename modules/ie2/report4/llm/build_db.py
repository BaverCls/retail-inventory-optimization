"""Build the read-only analytics database (analyst.db, SQLite) for the LLM analyst.

Run after the IE-2 chain (step2.py ... build_results_xlsx.py), from the llm folder:
    python build_db.py
Sources (all in the parent report4 folder):
    data.xlsx                        team workbook (observed vending-machine 9561 data)
    IE2_Report4_Results_v2.xlsx      IE-2 model results (derived / scenario data)
Nothing is typed in by hand: every table is copied from these two files.
"""
import os
import sqlite3
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL_DATA = Path(HERE).parent / "data.xlsx"
CURATED_DATA = Path(__file__).resolve().parents[4] / "data" / "reference" / "Otomat_9561_Veri_Seti.xlsx"
SRC_DATA = LOCAL_DATA if LOCAL_DATA.exists() else CURATED_DATA
SRC_IE2 = os.path.join(HERE, "..", "IE2_Report4_Results_v2.xlsx")
DB = os.path.join(HERE, "analyst.db")

TEST_START = "2008-11-24"          # first visit of the test period (joint decision D1)


def build():
    # ---------------------------------------------------------------- observed data (team workbook)
    pr = pd.read_excel(SRC_DATA, "Ürünler")
    products = pd.DataFrame({
        "product_id": pr["Ürün ID"], "product_name": pr["Ürün adı"], "category": pr["Kategori"],
        "manufacturer": pr["Üretici"], "first_seen": pd.to_datetime(pr["İlk görüldüğü"]).dt.strftime("%Y-%m-%d"),
        "last_seen": pd.to_datetime(pr["Son görüldüğü"]).dt.strftime("%Y-%m-%d"),
        "visits_on_shelf": pr["Rafta olduğu ziyaret"], "total_units_sold": pr["Toplam satış (adet)"],
        "median_price": pr["Medyan fiyat"], "median_unit_cost": pr["Medyan birim maliyet"]})

    vi = pd.read_excel(SRC_DATA, "Ziyaretler")
    visits = pd.DataFrame({
        "visit_id": vi["Ziyaret ID"], "visited_at": pd.to_datetime(vi["Ziyaret zamanı"]).dt.strftime("%Y-%m-%d %H:%M:%S"),
        "year": vi["Yıl"], "days_since_previous_visit": vi["Önceki ziyaretten gün"],
        "units_sold": vi["Toplam satış (adet)"], "revenue": vi["Toplam ciro"]})
    visits["is_test_period"] = (visits.visited_at >= TEST_START).astype(int)

    sv = pd.read_excel(SRC_DATA, "Slot_Ziyaret")
    ts = pd.to_datetime(sv["Ziyaret zamanı"])
    slot_visits = pd.DataFrame({
        "visit_id": sv["Ziyaret ID"], "visited_at": ts.dt.strftime("%Y-%m-%d %H:%M:%S"),
        "week_start": (ts.dt.normalize() - pd.to_timedelta(ts.dt.day_of_week, unit="D")).dt.strftime("%Y-%m-%d"),
        "slot_id": sv["Slot ID"], "product_id": sv["Ürün ID"], "slot_capacity_recorded": sv["Slot kapasitesi"],
        "par_level": sv["Dolum hedefi (par)"], "stock_on_arrival": sv["Varış stoku"], "units_added": sv["Eklenen"],
        "units_removed": sv["Çıkarılan"], "units_spoiled": sv["Bozulan"], "stock_after_visit": sv["Ziyaret sonu stok"],
        "units_sold": sv["Satılan (adet)"], "unit_price": sv["Birim fiyat"], "unit_cost": sv["Birim maliyet"],
        "revenue": sv["Ciro"], "gross_profit": sv["Brüt kâr"], "empty_on_arrival": sv["Varışta boş (1/0)"],
        "product_changed_in_slot": sv["Slotta ürün değişti (1/0)"], "quality_flag": sv["Kalite işareti"].fillna("")})
    slot_visits["is_test_period"] = (slot_visits.visited_at >= TEST_START).astype(int)

    weekly = (slot_visits.groupby(["week_start", "product_id"], as_index=False)
              .agg(units_sold=("units_sold", "sum"), revenue=("revenue", "sum"), gross_profit=("gross_profit", "sum"),
                   empty_slot_visits=("empty_on_arrival", "sum")))
    weekly["is_test_period"] = (weekly.week_start >= TEST_START).astype(int)

    # ---------------------------------------------------------------- IE-2 results (results workbook)
    pp = pd.read_excel(SRC_IE2, "Product_parameters")
    ie2_product_parameters = pd.DataFrame({
        "product_id": pp.product_id, "product_name": pp.product_name, "abc_class": pp.abc_class,
        "abc_class_test_period": pp.abc_class_test_period, "forecast_units_per_week": pp["forecast_week (IE-1)"],
        "forecast_sd_per_week": pp["sigma_week (IE-1)"], "unit_margin": pp.unit_margin, "unit_cost": pp.unit_cost,
        "slot_capacity_recorded": pp.slot_capacity_recorded, "slot_capacity_physical": pp.slot_capacity_physical,
        "slots_operator": pp.slots_operator, "slots_dp_actual_visits": pp["slots_DP_2.85wk"],
        "slots_dp_3_per_week": pp.slots_DP_3wk, "slots_dp_2_per_week": pp.slots_DP_2wk, "slots_dp_1_per_week": pp.slots_DP_1wk,
        "order_up_to_level_2_per_week": pp["S_2wk (units)"], "reorder_level_2_per_week": pp["s_2wk (units)"],
        "operator_reorder_level": pp.operator_s_op, "operator_order_up_to_level": pp.operator_S_op,
        "operator_rule_accuracy": pp.operator_rule_accuracy, "test_units_sold": pp.test_units_sold,
        "test_gross_profit": pp.test_gross_profit})

    sc = pd.read_excel(SRC_IE2, "Scenario_results")
    ie2_scenarios = sc.rename(columns={"scenario": "scenario_name", "gp": "gross_profit", "lost": "units_lost",
                                       "lost_gp": "lost_gross_profit", "sales": "units_sold", "demand": "demand_units",
                                       "refills": "product_refills", "hold": "holding_cost", "avg_stock": "average_stock_units",
                                       "net_K5": "net_contribution_k5", "net_K10": "net_contribution_k10",
                                       "net_K20": "net_contribution_k20"})
    ie2_scenarios["is_operator_baseline"] = (ie2_scenarios.scenario_name == "S0 operator (historical replay)").astype(int)
    ie2_scenarios["is_recommended_policy"] = (ie2_scenarios.scenario_name == "F 2/wk Mon-Thu | DP slots, (R,s,S)").astype(int)

    pres = pd.read_excel(SRC_IE2, "Product_results").rename(
        columns={"scenario": "scenario_name", "sales": "units_sold", "lost": "units_lost", "lost_gp": "lost_gross_profit",
                 "avg_stock": "average_stock_units"})

    pa = pd.read_excel(SRC_IE2, "Pareto_dead_stock")
    ie2_pareto = pa.rename(columns={"abc_class_handoff": "abc_class", "gp_share": "gross_profit_share",
                                    "cum_gp_share": "cumulative_gross_profit_share",
                                    "test_gross_profit": "test_gross_profit"})
    for c in ("slow_moving", "dead_stock", "dead_by_cover", "dead_by_zero_sale_run"):
        ie2_pareto[c] = ie2_pareto[c].astype(int)

    # ---------------------------------------------------------------- write
    tables = {"products": products, "visits": visits, "slot_visits": slot_visits, "weekly_product_sales": weekly,
              "ie2_product_parameters": ie2_product_parameters, "ie2_scenarios": ie2_scenarios,
              "ie2_product_results": pres, "ie2_pareto_dead_stock": ie2_pareto}
    with NamedTemporaryFile(dir=Path(DB).resolve().parent, suffix=".db", delete=False) as handle:
        target = Path(handle.name)
    try:
        con = sqlite3.connect(target)
        try:
            for name, df in tables.items():
                df.to_sql(name, con, index=False)
            con.execute("CREATE INDEX ix_sv_product ON slot_visits(product_id)")
            con.execute("CREATE INDEX ix_sv_visit ON slot_visits(visit_id)")
            con.execute("CREATE INDEX ix_pr_scen ON ie2_product_results(scenario_name)")
            con.commit()
        finally:
            con.close()
        os.replace(target, DB)
    finally:
        target.unlink(missing_ok=True)
    print("saved", DB, {k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    build()
