import type { AnalystAnswer } from "../api/finalPlanning.ts";

type Cell = string | number | null;

/** Columns that say what a row is about, rather than measure it. */
const dimensions = new Set([
  "name", "product_id", "week_start", "target_week", "visits_per_week", "policy", "abc_class", "abc_class_test_period",
]);
export const dateColumns = new Set(["week_start", "target_week"]);
export const shareColumns = new Set(["fill_rate", "gross_profit_share"]);
export const flagColumns = new Set(["slow_moving", "dead_stock"]);

export interface AnswerChart {
  kind: "columns" | "bars";
  measure: string;
  items: { label: string; value: number }[];
}

/** The first measure as a chart, or null when the rows read better as a table. */
export function answerChart(
  answer: AnalystAnswer,
  format: (column: string, value: Cell) => string | null,
): AnswerChart | null {
  const { columns, rows } = answer;
  const measure = columns.findIndex((column) => !dimensions.has(column) && !flagColumns.has(column));
  if (measure < 0 || rows.length < 2 || rows.length > 30) return null;
  const values = rows.map((row) => row[measure]);
  if (!values.every((value): value is number => typeof value === "number" && value >= 0)) return null;
  const varying = columns.flatMap((column, index) =>
    dimensions.has(column) && rows.some((row) => row[index] !== rows[0][index]) ? [index] : []);
  const named = varying.some((index) => columns[index] === "name");
  const used = varying.filter((index) => !(named && columns[index] === "product_id"));
  const labels = rows.map((row) =>
    used.map((index) => format(columns[index], row[index])).filter((label) => label !== null).join(", "));
  if (!used.length || new Set(labels).size !== rows.length) return null;
  const dated = used.length === 1 && dateColumns.has(columns[used[0]]);
  return {
    kind: dated && rows.length <= 16 ? "columns" : "bars",
    measure: columns[measure],
    items: labels.map((label, index) => ({ label, value: values[index] })),
  };
}
