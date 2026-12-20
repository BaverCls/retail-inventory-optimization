import type {
  CatalogProduct, ForecastDetail, ForecastPoint, ModelName, ProductPerformance, SalesTotals, WeeklySales,
} from "../api/types.ts";

export const modelLabel: Record<ModelName, string> = {
  holt_winters: "Holt-Winters",
  gradient_boosting: "Gradient Boosting",
};

export function filterProducts<T extends CatalogProduct>(
  products: readonly T[],
  search: string,
  category: string,
  presence: string,
) {
  const query = search.trim().toLowerCase();
  return products.filter((product) =>
    (!query || product.name.toLowerCase().includes(query)
      || (product.manufacturer ?? "").toLowerCase().includes(query) || String(product.product_id) === query)
    && (!category || product.category.toLowerCase() === category.toLowerCase())
    && (presence === "" || product.present_at_latest_machine_visit === (presence === "final")),
  );
}

export function weekAfter(week: string, offset = 1) {
  const day = new Date(week + "T00:00:00Z");
  day.setUTCDate(day.getUTCDate() + 7 * offset);
  return day.toISOString().slice(0, 10);
}

/** Every week between the first and last observation, with null where nothing was recorded. */
export function salesTimeline(weekly: readonly WeeklySales[]) {
  const records = new Map(weekly.map((record) => [record.week_start, record]));
  const dates = [...records.keys()].sort();
  const rows: { week: string; record: WeeklySales | null }[] = [];
  for (let week = dates[0]; week && week <= dates[dates.length - 1]; week = weekAfter(week)) {
    rows.push({ week, record: records.get(week) ?? null });
  }
  return rows;
}

/** Position of a date on a weekly axis, in weeks after the first week. */
export function weekPosition(firstWeek: string, date: string) {
  return (Date.parse(date.slice(0, 10)) - Date.parse(firstWeek)) / (7 * 24 * 60 * 60 * 1000);
}

export type WeeklyMetric = "units" | "revenue" | "empty";

export function emptyShare(sales: SalesTotals) {
  return sales.slot_observations ? sales.empty_on_arrival_count / sales.slot_observations : null;
}

export function weeklyValue(record: WeeklySales, metric: WeeklyMetric) {
  return metric === "units" ? record.units_sold : metric === "revenue" ? Number(record.revenue) : emptyShare(record);
}

/** Weekly mean (or empty-slot share) of the last full calendar year against the year before it. */
export function annualChange(weekly: readonly WeeklySales[], metric: WeeklyMetric) {
  const years = new Map<string, WeeklySales[]>();
  for (const record of weekly) {
    const year = record.week_start.slice(0, 4);
    years.set(year, [...years.get(year) ?? [], record]);
  }
  const full = [...years].filter(([, records]) => records.length >= 52).sort(([a], [b]) => a.localeCompare(b));
  const value = (records: WeeklySales[]) => {
    const sum = (pick: (record: WeeklySales) => number) => records.reduce((total, record) => total + pick(record), 0);
    return metric === "empty" ? sum((record) => record.empty_on_arrival_count) / sum((record) => record.slot_observations)
      : sum((record) => weeklyValue(record, metric)!) / records.length;
  };
  const [previous, current] = full.slice(-2);
  if (!current || Number(current[0]) !== Number(previous[0]) + 1) return null;
  const change = { year: current[0], previous: value(previous[1]), current: value(current[1]) };
  return change.previous > 0 && Number.isFinite(change.current) ? change : null;
}

/** Products by gross profit, how many make half of it, and their part of all empty-slot observations. */
export function leadingProducts(products: readonly ProductPerformance[]) {
  const profit = (item: ProductPerformance) => Number(item.sales.gross_profit);
  const ranked = [...products].sort((a, b) => profit(b) - profit(a));
  const total = ranked.reduce((sum, item) => sum + profit(item), 0);
  const empty = (items: readonly ProductPerformance[]) =>
    items.reduce((sum, item) => sum + item.sales.empty_on_arrival_count, 0);
  let count = 0;
  for (let sum = 0; total > 0 && sum < total / 2; count++) sum += profit(ranked[count]);
  return { ranked, count, emptyPart: empty(ranked) ? empty(ranked.slice(0, count)) / empty(ranked) : null };
}

export type ProductSort = "name" | "units" | "profit" | "empty";

export function sortProducts(products: readonly ProductPerformance[], key: ProductSort, descending: boolean, language: string) {
  const value = ({ sales }: ProductPerformance) => key === "units" ? sales.units_sold
    : key === "profit" ? Number(sales.gross_profit) : emptyShare(sales) ?? -1;
  return [...products].sort((a, b) =>
    (key === "name" ? a.name.localeCompare(b.name, language) : value(a) - value(b)) * (descending ? -1 : 1));
}

/** The dataset marks consolidated products with "(Con)". Tight labels leave it out. */
export function shortName(name: string) {
  return name.replace(" (Con)", "");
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
