export type Values = readonly (number | null)[];

/** The smallest round axis limit that contains the value. */
export function niceLimit(value: number) {
  if (!(value > 0)) return 1;
  const power = 10 ** Math.floor(Math.log10(value));
  return [1, 1.5, 2, 3, 4, 5, 6, 8, 10].map((step) => step * power).find((step) => step >= value) ?? 10 * power;
}

/** Axis limits that start at zero, or below it when an estimate is negative. */
export function axisLimits(series: readonly Values[]): [number, number] {
  const values = series.flat().filter((value): value is number => value !== null);
  const low = Math.min(0, ...values);
  return [low < 0 ? -niceLimit(-low) : 0, niceLimit(Math.max(0, ...values))];
}

/** Path in a 1000 x 300 box. Missing values leave a gap and an isolated value draws a short dash. */
export function linePath(values: Values, [low, high]: readonly [number, number]) {
  const x = (index: number) => values.length > 1 ? 1000 * index / (values.length - 1) : 500;
  const y = (value: number) => 300 - 300 * (value - low) / (high - low);
  let path = "";
  values.forEach((value, index) => {
    if (value === null) return;
    const connected = index > 0 && values[index - 1] !== null;
    path += (connected ? "L" : "M") + x(index).toFixed(1) + " " + y(value).toFixed(1);
    if (!connected && (index === values.length - 1 || values[index + 1] === null)) path += "h4";
  });
  return path;
}

/** Trailing mean over the recorded weeks of a window. It is null until the window is full. */
export function trailingMean(values: Values, window = 8): (number | null)[] {
  return values.map((value, index) => {
    if (value === null || index < window - 1) return null;
    const recorded = values.slice(index - window + 1, index + 1).filter((item): item is number => item !== null);
    return recorded.reduce((sum, item) => sum + item, 0) / recorded.length;
  });
}

/** Means over consecutive groups of weeks, for a small trend line. */
export function condensed(values: Values, size = 4): (number | null)[] {
  return Array.from({ length: Math.ceil(values.length / size) }, (_, i) => {
    const recorded = values.slice(i * size, (i + 1) * size).filter((item): item is number => item !== null);
    return recorded.length ? recorded.reduce((sum, item) => sum + item, 0) / recorded.length : null;
  });
}

/** Axis labels: the first week of each year for long periods, otherwise evenly spaced weeks. */
export function weekTicks(weeks: readonly string[]): { index: number; year: boolean }[] {
  if (weeks.length > 60) {
    return weeks.flatMap((week, index) =>
      index === 0 || week.slice(0, 4) !== weeks[index - 1].slice(0, 4) ? [{ index, year: true }] : []);
  }
  const count = Math.min(4, weeks.length);
  return Array.from({ length: count }, (_, i) =>
    ({ index: count > 1 ? Math.round(i * (weeks.length - 1) / (count - 1)) : 0, year: false }));
}
