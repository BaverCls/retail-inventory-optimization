export type Report4Horizon = 1 | 4;
export type Report4Model = "naive" | "seasonal_naive" | "holt_winters" | "lightgbm";
export type Report4Variant = "damped_holt" | "seasonal_holt_winters";
export type Report4Scope = "overall" | "product" | "abc_retrospective" | "abc_training" |
  "stockout" | "intermittency" | "holt_variant";

interface Coverage {
  product_weeks: number;
  positive_actual_weeks: number;
  stockout_flagged_weeks: number;
  origin_ineligible_weeks: number;
}

export interface Report4Run {
  run_id: string;
  created_at: string;
  protocol: "report4-rolling-origin-v1";
  pos_id: number;
  evaluation_start: string;
  evaluation_end: string;
  planning_origin: string;
  planning_horizon: number;
  coverage: {
    evaluation_products: number;
    planning_candidates: number;
    horizons: Record<Report4Horizon, Coverage>;
    exclusions: Record<string, number>;
    planning_statuses: Record<string, number>;
  };
}

export interface Report4Product {
  product_id: number;
  product_name: string;
  evaluation_eligible: boolean;
  exclusion_reason: string | null;
  abc_retrospective: string | null;
  abc_training: string | null;
  first_observed_week: string | null;
  last_observed_week: string | null;
  initial_training_weeks: number;
  observed_test_weeks: number;
  planning_candidate: boolean;
}

export interface Report4Detail extends Report4Run {
  products: Report4Product[];
}

export interface Report4Metric {
  model: Report4Model;
  scope: Report4Scope;
  group_key: string;
  metrics: {
    mae: number | null;
    mase: number | null;
    mape: number | null;
    wape: number | null;
    bias: number | null;
    undefined: Record<string, string>;
    scheduled_count: number;
    paired_count: number;
    observed_count: number;
    positive_actual_count: number;
    zero_actual_count: number;
    mape_count: number;
    mase_product_count: number;
    product_count: number;
    failed_count: number;
    ineligible_count: number;
    fallback_count: number;
  };
}

export interface Report4Point {
  model: Report4Model;
  origin_week: string;
  target_week: string;
  actual_units: number;
  predicted_units: number | null;
  status: "ok" | "fallback" | "failed" | "ineligible";
  reason: string | null;
  stockout_flagged: boolean;
}

export interface Report4Evaluation {
  run_id: string;
  horizon: Report4Horizon;
  product_id: number | null;
  metrics: Report4Metric[];
  common_metrics: Report4Metric[];
  points: Report4Point[];
  best_product_mae_models: Report4Model[];
}

export interface Report4Planning {
  run_id: string;
  planning_origin: string;
  planning_cutoff: string;
  planning_horizon: number;
  classification_cutoff: string;
  currency: null;
  product: {
    product_id: number;
    product_name: string;
    abc_class: string | null;
    planning_status: "not_candidate" | "ineligible" | "failed" | "ok";
    planning_reason: string | null;
    actual_method: Report4Variant | null;
    forecast_week: number | null;
    forecast_total: number | null;
    sigma_week: number | null;
    residual_count: number | null;
    slots_observed: number | null;
    slot_capacity: string | null;
    unit_price: string | null;
    unit_cost: string | null;
    unit_margin: string | null;
    assortment_input_ready: boolean;
  };
  values: { target_week: string; predicted_units: number }[];
}
