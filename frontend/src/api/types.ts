export interface SalesTotals {
  units_sold: number;
  revenue: string;
  gross_profit: string;
  units_spoiled: number;
  slot_observations: number;
  empty_on_arrival_count: number;
}

export interface Overview {
  pos_id: number;
  first_visit_at: string | null;
  last_visit_at: string | null;
  visit_count: number;
  historical_product_count: number;
  latest_visit_product_count: number;
  empty_on_arrival_rate: number | null;
  sales: SalesTotals;
}

export interface WeeklySales extends SalesTotals {
  week_start: string;
}

export interface CatalogProduct {
  product_id: number;
  name: string;
  category: string;
  manufacturer: string;
  present_at_latest_machine_visit?: boolean;
}

export interface ProductPerformance extends CatalogProduct {
  sales: SalesTotals;
  /** Aligned to the list's weeks; null marks a week without an observation. */
  weekly_units: (number | null)[];
}

export interface ProductPerformanceList {
  weeks: string[];
  items: ProductPerformance[];
}

export interface MachineSlot {
  slot_id: string;
  tray_number: number;
  column_number: number;
  product_id: number;
  product_name: string;
  capacity: number;
  arrival_stock: number;
  ending_stock: number;
}

export interface MachineSnapshot {
  visit_id: number | null;
  visited_at: string | null;
  slots: MachineSlot[];
  largest_assortment_change: {
    visited_at: string;
    products_added: number;
    products_removed: number;
    slots_before: number;
    slots_after: number;
  } | null;
}

export interface ProductDetail extends CatalogProduct {
  present_at_latest_machine_visit: boolean;
  sales: SalesTotals;
  latest_stock_observation: {
    visit_id: number;
    visited_at: string;
    slot_count: number;
    capacity: number;
    arrival_stock: number;
    ending_stock: number;
  } | null;
}

export interface ProductWeeklySales extends WeeklySales {
  distinct_slots: number;
  average_slot_capacity: string;
  average_unit_price: string;
}

export interface Page<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

export type ModelName = "holt_winters" | "gradient_boosting";

export interface ForecastRun {
  run_id: string;
  created_at: string;
  anchor_week: string;
  horizon_weeks: number;
  holdout_weeks: number;
}

export interface ForecastSummary {
  product_id: number;
  product_name: string;
  run: ForecastRun;
  present_at_final_visit: boolean;
  observed_weeks: number;
  usable_weeks: number;
  zero_sales_weeks: number;
  preferred_model: ModelName | null;
  comparison_reason: string;
}

export interface ForecastModel {
  model: ModelName;
  evaluation_status: "ok" | "failed" | "ineligible";
  evaluation_reason: string | null;
  mape: number | null;
  mase: number | null;
  future_status: "ok" | "failed" | "skipped";
  future_reason: string | null;
}

export interface ForecastDetail extends ForecastSummary {
  window_start: string | null;
  window_end: string | null;
  evaluation_train_start: string | null;
  evaluation_train_end: string | null;
  test_start: string | null;
  test_end: string | null;
  models: ForecastModel[];
}

export interface ForecastPoint {
  model: ModelName;
  week_start: string;
  predicted_units: number;
  actual_units: number | null;
}

export interface ForecastSeries {
  kind: "evaluation" | "future";
  forecast: ForecastDetail;
  points: ForecastPoint[];
}

export type Algorithm = "greedy" | "dynamic_programming";

export interface AlgorithmSummary {
  algorithm: Algorithm;
  objective_value: string;
  selected_count: number;
  capacity_used: number;
  remaining_capacity: number;
  capacity_utilization: number | null;
  runtime_ns: number;
  status: "ok";
}

interface Source {
  kind: "observed" | "derived" | "model_generated" | "assumed" | "ie2_supplied";
  description: string;
}

export interface OptimizationRun {
  run_id: string;
  created_at: string;
  implementation_version: number;
  mode: "explicit" | "forecast_demo";
  approval_status: "provisional" | "approved";
  approval_reference: string | null;
  provenance: {
    candidate_policy: string;
    contribution: Source;
    capacity_requirement: Source;
    total_capacity: Source;
  };
  source_forecast_run: ForecastRun | null;
  source_visit_id: number | null;
  source_visited_at: string | null;
  total_capacity: number;
  capacity_unit: string;
  contribution_unit: string;
  candidate_count: number;
  excluded_count: number;
  objective_difference: string;
  relative_objective_gap: number | null;
  warnings: string[];
  results: AlgorithmSummary[];
}

export interface OptimizationDetail extends OptimizationRun {
  candidates: {
    product_id: number;
    product_name: string;
    contribution: string;
    capacity_requirement: number;
    forecast_model: ModelName | null;
  }[];
  exclusions: { product_id: number; reason: string; detail: string | null }[];
  results: (AlgorithmSummary & { selected_product_ids: number[] })[];
}

// Saved what-if results of the CEN-2 scenario engine (model-generated, read-only).
export interface ScenarioKpi {
  mean: number | null;
  ci_low: number | null;
  ci_high: number | null;
  unit: string;
}

export interface ScenarioSummary {
  scenario_id: string;
  group: string;
  description: string;
  visit_schedule: string;
  visits_per_week: number;
  slot_allocation: string;
  replenishment_policy: string;
  demand_multiplier: number;
  walk_away_prob: number;
  horizon_days: number;
  replications: number;
  seed: number;
  slots_used: number;
  products_on_shelf: number;
  shelf_units: number;
  kpis: Record<string, ScenarioKpi>;
}

export interface ScenarioSet {
  title: string;
  status: string;
  data_source: string;
  demand_model: { distribution: string; weekend_factor: number; weekend_sd: number; products: number };
  walk_away_prob: { value: number; supported_range: [number, number]; kind: string };
  horizon_days: number;
  replications: number;
  start: string;
  assumptions: string[];
  how_to_read: string;
  kpi_definitions: Record<string, { unit: string; meaning: string }>;
  scenarios: ScenarioSummary[];
}

export interface ScenarioProduct {
  product_id: number;
  name: string;
  demand: number | null;
  first_choice_sales: number | null;
  substitute_sales: number | null;
  lost_sales: number | null;
  stockout_days: number | null;
  fill_rate_first_choice: number | null;
  share: number | null;
  slots: number;
  shelf_units: number;
}

export interface ScenarioDetail extends ScenarioSummary {
  products: ScenarioProduct[];
}
