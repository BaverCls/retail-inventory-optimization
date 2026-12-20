import type { ScenarioKpi, ScenarioSummary } from "../api/types.ts";

// KPIs offered in the comparison chart, in display order.
export const chartKpis = ["fill_rate", "lost_sales", "net_contribution", "product_refills"] as const;
export type ChartKpi = typeof chartKpis[number];

const P_SUFFIXES = ["_p_low", "_p_high"] as const;

export function scenarioGroups(scenarios: ScenarioSummary[]) {
  return [...new Set(scenarios.map(({ group }) => group))];
}

export function scenariosInGroup(scenarios: ScenarioSummary[], group: string | null) {
  return group ? scenarios.filter((item) => item.group === group) : scenarios;
}

/** The base run of a p-range variant (A_visits_5_p_low -> A_visits_5). */
export function baseScenarioId(id: string) {
  const suffix = P_SUFFIXES.find((item) => id.endsWith(item));
  return suffix ? id.slice(0, -suffix.length) : id;
}

export type Variant = "low" | "base" | "high";

export function scenarioVariant(id: string): Variant {
  return id.endsWith("_p_low") ? "low" : id.endsWith("_p_high") ? "high" : "base";
}

/** The group a p-range variant belongs to ("A. Visit schedule (p range)" -> "A. Visit schedule"). */
export function baseGroup(group: string) {
  return group.replace(/ \(p range\)$/, "");
}

/** A KPI of a scenario at the low and high end of the supported walk-away range, when both were run. */
export function walkAwayRange(scenarios: ScenarioSummary[], id: string, kpi: string) {
  const base = baseScenarioId(id);
  const byId = new Map(scenarios.map((item) => [item.scenario_id, item]));
  const low = byId.get(base + "_p_low")?.kpis[kpi]?.mean;
  const high = byId.get(base + "_p_high")?.kpis[kpi]?.mean;
  return low == null || high == null ? null : { low, high };
}

/** One bar per scenario; error holds the distance to the 95% confidence limits. */
export function kpiChartRows(scenarios: ScenarioSummary[], kpi: string) {
  return scenarios.flatMap((item) => {
    const value = item.kpis[kpi];
    if (value?.mean == null) return [];
    const error: [number, number] = [
      value.ci_low == null ? 0 : Math.max(0, value.mean - value.ci_low),
      value.ci_high == null ? 0 : Math.max(0, value.ci_high - value.mean),
    ];
    return [{ id: item.scenario_id, label: item.description, mean: value.mean, error }];
  });
}

export function kpiFormatter(language: "en" | "tr") {
  const locale = language === "tr" ? "tr-TR" : "en-US";
  const share = new Intl.NumberFormat(locale, { style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const oneDecimal = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 });
  const whole = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 });
  return (value: number | null | undefined, unit: string) => {
    if (value == null) return null;
    if (unit === "share") return share.format(value);
    return Math.abs(value) >= 100 ? whole.format(value) : oneDecimal.format(value);
  };
}

export function kpiValue(item: ScenarioSummary, kpi: string): ScenarioKpi | undefined {
  return item.kpis[kpi];
}
