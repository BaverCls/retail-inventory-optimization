export interface Performance {
  visits: number;
  refills: number;
  fill_rate: number;
  lost_sales: number;
  net_contribution: number;
}

export interface PlanProduct {
  product_id: number;
  name: string;
  abc: string;
  observed_slots: number;
  dp_slots: number;
  greedy_slots: number;
  capacity: number;
  reorder_point: number;
  target_stock: number;
}

export interface Schedule {
  visits_per_week: number;
  weekdays: number[];
  review_days: number;
  dp_objective: number;
  greedy_objective: number;
  observed_objective: number;
  performance: Performance;
  products: PlanProduct[];
}

export interface SavedPlan {
  run_id: string;
  plan: { forecast_run_id: string; baseline: Performance; schedules: Schedule[] };
}

export interface AnalystAnswer {
  status: "ok" | "not_configured" | "provider_error" | "data_unavailable" | "unsupported";
  view: "sales" | "forecasts" | "plans" | "policies" | "diagnostics" | null;
  columns: string[];
  rows: (string | number | null)[][];
  truncated: boolean;
  explanation: string | null;
}
