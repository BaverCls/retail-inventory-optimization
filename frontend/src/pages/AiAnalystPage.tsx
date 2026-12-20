import { useEffect, useRef, useState, type FormEvent } from "react";
import type { AnalystAnswer } from "../api/finalPlanning";
import { ColumnChart } from "../components/charts/LineChart";
import { Bar, Notice } from "../components/common/Ui";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import type { MessageKey } from "../i18n/messages";
import { answerChart, dateColumns, flagColumns, shareColumns } from "../utils/analystPresentation";

const statuses: Record<Exclude<AnalystAnswer["status"], "ok">, MessageKey> = {
  not_configured: "analystMissingKey", provider_error: "analystProviderError",
  data_unavailable: "errorDatabase", unsupported: "analystUnsupported",
};
const views: Record<NonNullable<AnalystAnswer["view"]>, MessageKey> = {
  sales: "analystSales", forecasts: "analystForecasts", plans: "analystPlans", policies: "analystPlans",
  diagnostics: "analystDiagnostics",
};
const columnLabels: Record<string, MessageKey> = {
  name: "product", product_id: "productId", week_start: "weekStarting", target_week: "weekStarting",
  units_sold: "unitsSold", predicted_units: "colPredicted", visits_per_week: "scPerWeek", dp_slots: "plannedSlots",
  greedy_slots: "colGreedySlots", operator_slots: "ie2ObservedSlots", reorder_point: "reorderPoint",
  target_stock: "targetStock", visits: "scVisits", refills: "scRefills", fill_rate: "scFillRate",
  lost_sales: "scLostSales", net_contribution: "scNetContribution", policy: "visitPlan", abc_class: "colAbc",
  abc_class_test_period: "colAbcTest", units_per_visit: "colUnitsPerVisit", gross_profit: "grossProfit",
  gross_profit_share: "colProfitShare", longest_zero_sale_weeks: "colZeroWeeks", weeks_of_cover: "colCover",
  slow_moving: "colSlow", dead_stock: "colDead", dead_units_end: "colDeadUnits", dead_value_end: "colDeadValue",
  value: "colValue",
};
const examples: { topic: MessageKey; questions: MessageKey[] }[] = [
  { topic: "topicSales", questions: ["askProfit", "askSales"] },
  { topic: "topicForecast", questions: ["askWeekly", "askForecast"] },
  { topic: "topicPlan", questions: ["askVisits", "askSlots"] },
  { topic: "topicProducts", questions: ["askDead", "askClass"] },
];

export function AiAnalystPage() {
  const { t } = useLocale();
  const [question, setQuestion] = useState("");
  const [asked, setAsked] = useState("");
  const [result, setResult] = useState<AnalystAnswer | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);

  async function ask(text: string) {
    if (!text.trim() || request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setAsked(text.trim());
    setBusy(true);
    setFailed(false);
    setResult(null);
    try {
      setResult(await workspace.askAnalyst(text.trim(), controller.signal));
    } catch {
      if (!controller.signal.aborted) setFailed(true);
    } finally {
      request.current = null;
      setBusy(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void ask(question);
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{t("analystTitle")}</h1>
          <p>{t("analystDescription")}</p>
        </div>
      </div>
      <div className="columns">
        <div className="wide">
          <form className="ask" onSubmit={submit}>
            <label className="sr-only" htmlFor="question">{t("analystQuestion")}</label>
            <input id="question" type="text" autoComplete="off" maxLength={500} placeholder={t("analystPlaceholder")}
              value={question} onChange={(event) => setQuestion(event.target.value)} />
            <button className="primary" type="submit" disabled={busy || !question.trim()}>{t("analystAsk")}</button>
          </form>
          <div className="answer" aria-live="polite">
            {asked && <h2>{asked}</h2>}
            {!asked && <p className="muted">{t("analystStart")}</p>}
            {busy && <Notice>{t("analystWorking")}</Notice>}
            {failed && (
              <div className="notice load-error" role="alert">
                <span>{t("errorNetwork")}</span>
                <button type="button" className="text-button" onClick={() => void ask(asked)}>{t("retry")}</button>
              </div>
            )}
            {result && result.status !== "ok" && <p className="explanation">{t(statuses[result.status])}</p>}
            {result?.status === "ok" && <Answer key={asked} result={result} />}
          </div>
        </div>
        <aside className="questions" aria-label={t("analyticQuestions")}>
          <h2 style={{ fontSize: 20 }}>{t("analyticQuestions")}</h2>
          {examples.map(({ topic, questions }) => (
            <section key={topic}>
              <h3>{t(topic)}</h3>
              {questions.map((key) => (
                <button type="button" key={key} disabled={busy} aria-pressed={asked === t(key)}
                  onClick={() => { setQuestion(t(key)); void ask(t(key)); }}>{t(key)}</button>
              ))}
            </section>
          ))}
        </aside>
      </div>
    </>
  );
}

function Answer({ result }: { result: AnalystAnswer }) {
  const { t, historicalDate, metric, number, shortDate } = useLocale();
  const [table, setTable] = useState(false);
  const label = (column: string) => columnLabels[column] ? t(columnLabels[column]) : column;

  function cellText(column: string, cell: string | number | null) {
    if (cell === null) return t("unavailable");
    if (typeof cell === "string") {
      if (dateColumns.has(column)) return historicalDate(cell);
      return column === "policy" ? policyName(cell) : cell;
    }
    if (flagColumns.has(column)) return t(cell ? "yes" : "no");
    return column === "product_id" ? String(cell) : shareColumns.has(column) ? metric(100 * cell, true) : metric(cell);
  }
  const policyName = (name: string) =>
    name === "IE-2 policy" ? t("ie2Replay") : name === "operator baseline" ? t("ie2Baseline") : name;

  const chart = answerChart(result, (column, value) => {
    if (value === null) return null;
    if (column === "visits_per_week") return t("visitsPerWeek", { visits: value });
    if (typeof value === "string" && dateColumns.has(column)) return shortDate(value);
    return cellText(column, value);
  });
  const limit = chart ? Math.max(...chart.items.map(({ value }) => value)) || 1 : 1;
  const showTable = table || !chart;
  return (
    <>
      {result.explanation
        ? <p className="explanation">{result.explanation}</p>
        : result.rows.length > 0 && <p className="explanation">{t("analystNoExplanation")}</p>}
      {chart && !showTable && (
        <>
          <h3>{label(chart.measure)}</h3>
          {chart.kind === "columns" ? (
            <ColumnChart label={label(chart.measure)} items={chart.items.map((item) =>
              ({ key: item.label, label: item.label, value: item.value, text: cellText(chart.measure, Math.round(item.value * 10) / 10) }))} />
          ) : (
            <div className="bar-list">{chart.items.map((item) => (
              <div key={item.label}><span className="name">{item.label}</span>
                <Bar after share={item.value / limit} value={cellText(chart.measure, item.value)} /></div>
            ))}</div>
          )}
        </>
      )}
      {showTable && result.rows.length > 0 && (
        <div className="table-scroll">
          <table>
            <thead><tr>{result.columns.map((column, j) => (
              <th key={column} className={isNumeric(result, j) ? "num" : undefined}>{label(column)}</th>
            ))}</tr></thead>
            <tbody>{result.rows.map((row, i) => (
              <tr key={i}>{row.map((cell, j) => (
                <td key={j} className={isNumeric(result, j) ? "num" : undefined}>{cellText(result.columns[j], cell)}</td>
              ))}</tr>
            ))}</tbody>
          </table>
        </div>
      )}
      <div className="toolbar" style={{ marginTop: 20 }}>
        <p className="muted">
          {result.view && t("sourceName", { source: t(views[result.view]) }) + " "}
          {t(result.truncated ? "analystTruncated" : "analystRows", { count: number(result.rows.length) })}
        </p>
        {chart && (
          <button type="button" className="text-button" onClick={() => setTable(!table)}>{t(table ? "showChart" : "showTable")}</button>
        )}
      </div>
    </>
  );
}

function isNumeric({ rows, columns }: AnalystAnswer, index: number) {
  return !flagColumns.has(columns[index]) && rows.some((row) => typeof row[index] === "number");
}
