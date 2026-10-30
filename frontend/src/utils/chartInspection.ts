// UI selection only; no analytical data is generated or recalculated.
export type ChartValue = string | number | null | undefined | [number, number];
export interface ChartDatum {
  label: string;
  [key: string]: ChartValue;
}
export interface InspectSeries {
  key: string;
  label: string;
  color: string;
  unit?: string;
  decimals?: number;
}

export function chartPointIndex(
  event: { activeTooltipIndex?: string | number | null },
  count: number,
): number | null {
  const raw = event.activeTooltipIndex;
  if (
    raw === undefined ||
    raw === null ||
    (typeof raw === "string" && raw.trim() === "")
  )
    return null;
  const index = Number(raw);
  return Number.isInteger(index) && index >= 0 && index < count ? index : null;
}

export function formatChartValue(
  value: ChartValue,
  series: Pick<InspectSeries, "unit" | "decimals">,
): string {
  if (value === null || value === undefined) return "—";
  const format = (number: number) =>
    number.toLocaleString("en-US", {
      maximumFractionDigits: series.decimals ?? 2,
    });
  const text = Array.isArray(value)
    ? `${format(value[0])}–${format(value[1])}`
    : typeof value === "number"
      ? format(value)
      : value;
  return series.unit === "₺"
    ? `₺${text}`
    : series.unit === "%"
      ? `${text}%`
      : `${text}${series.unit ? ` ${series.unit}` : ""}`;
}

export function toggleChartSeries(
  visible: readonly string[],
  key: string,
): string[] {
  return visible.includes(key)
    ? visible.length === 1
      ? [...visible]
      : visible.filter((item) => item !== key)
    : [...visible, key];
}
