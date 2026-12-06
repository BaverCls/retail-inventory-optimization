import type { CatalogProduct, ForecastDetail, ForecastPoint, ModelName, WeeklySales } from "../api/types.ts";

export const modelLabel: Record<ModelName, string> = {
  holt_winters: "Holt-Winters",
  gradient_boosting: "Gradient Boosting",
};

export function filterProducts(
  products: readonly CatalogProduct[],
  search: string,
  category: string,
  presence: string,
) {
  const query = search.trim().toLowerCase();
  return products.filter((product) =>
    (!query || product.name.toLowerCase().includes(query) || String(product.product_id) === query)
    && (!category || product.category.toLowerCase() === category.toLowerCase())
    && (presence === "" || product.present_at_latest_machine_visit === (presence === "final")),
  );
}

export function weekAfter(week: string, offset = 1) {
  const day = new Date(week + "T00:00:00Z");
  day.setUTCDate(day.getUTCDate() + 7 * offset);
  return day.toISOString().slice(0, 10);
}

export function salesTimeline(weekly: WeeklySales[]) {
  const points = new Map(weekly.map((point) => [point.week_start, point.units_sold]));
  const dates = [...points.keys()].sort();
  const rows: { week: string; units: number | null }[] = [];
  for (let week = dates[0]; week && week <= dates[dates.length - 1]; week = weekAfter(week)) {
    rows.push({ week, units: points.get(week) ?? null });
  }
  return rows;
}

export interface ForecastChartRow {
  week: string;
  actual: number | null;
  holt_winters_evaluation: number | null;
  gradient_boosting_evaluation: number | null;
  holt_winters_future: number | null;
  gradient_boosting_future: number | null;
}

export function forecastChart(detail: ForecastDetail, evaluation: ForecastPoint[], future: ForecastPoint[]) {
  const rows = new Map<string, ForecastChartRow>();
  const dates = [...evaluation, ...future].map((point) => point.week_start).sort();
  for (let week = dates[0]; week && week <= dates[dates.length - 1]; week = weekAfter(week)) {
    rows.set(week, {
      week, actual: null,
      holt_winters_evaluation: null, gradient_boosting_evaluation: null,
      holt_winters_future: null, gradient_boosting_future: null,
    });
  }
  for (const point of evaluation) {
    const row = rows.get(point.week_start);
    if (!row) continue;
    if (point.actual_units !== null) row.actual = point.actual_units;
    if (detail.models.some(({ model, evaluation_status }) => model === point.model && evaluation_status === "ok")) {
      row[`${point.model}_evaluation`] = point.predicted_units;
    }
  }
  for (const point of future) {
    const row = rows.get(point.week_start);
    if (row && detail.models.some(({ model, future_status }) => model === point.model && future_status === "ok")) {
      row[`${point.model}_future`] = point.predicted_units;
    }
  }
  return [...rows.values()];
}

export function preferredForecastTotal(detail: ForecastDetail, chart: ForecastChartRow[]): number | null {
  const model = detail.preferred_model;
  if (!model || !detail.run.horizon_weeks) return null;
  let total = 0;
  for (let i = 1; i <= detail.run.horizon_weeks; i++) {
    const row = chart.find(({ week }) => week === weekAfter(detail.run.anchor_week, i));
    const predicted = row?.[`${model}_future`];
    if (predicted == null) return null;
    total += predicted;
  }
  return total;
}
