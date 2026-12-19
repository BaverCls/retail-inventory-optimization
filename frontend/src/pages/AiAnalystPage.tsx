import { useEffect, useRef, useState, type FormEvent } from "react";
import type { AnalystAnswer } from "../api/finalPlanning";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import { PageHeader, SectionCard } from "../components/common/Ui";
import type { MessageKey } from "../i18n/messages";

const statuses: Record<Exclude<AnalystAnswer["status"], "ok">, MessageKey> = {
  not_configured: "analystMissingKey", provider_error: "analystProviderError",
  data_unavailable: "errorDatabase", unsupported: "analystUnsupported",
};
const views: Record<NonNullable<AnalystAnswer["view"]>, MessageKey> = {
  sales: "analystSales", forecasts: "analystForecasts", plans: "analystPlans", policies: "analystPlans",
  diagnostics: "analystDiagnostics",
};

export function AiAnalystPage() {
  const { t, metric, number } = useLocale();
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<AnalystAnswer | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim() || request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setFailed(false);
    setResult(null);
    try {
      setResult(await workspace.askAnalyst(question.trim(), controller.signal));
    } catch {
      if (!controller.signal.aborted) setFailed(true);
    } finally {
      request.current = null;
      setBusy(false);
    }
  }
  return (
    <>
      <PageHeader title={t("analyst")} description={t("analystDescription")} />
      <SectionCard title={t("analyticQuestions")}>
        <form className="stack" onSubmit={submit}>
          <label className="field">
            <span>{t("analystQuestion")}</span>
            <textarea value={question} maxLength={500} rows={3} onChange={(event) => setQuestion(event.target.value)} />
          </label>
          <div><button className="btn btn-primary" type="submit" disabled={busy || !question.trim()}>
            {t(busy ? "analystWorking" : "analystAsk")}
          </button></div>
        </form>
        <div aria-live="polite">
          {failed && <p role="alert">{t("errorNetwork")}</p>}
          {result && result.status !== "ok" && <p>{t(statuses[result.status])}</p>}
          {result?.status === "ok" && <>
            {result.explanation
              ? <p><strong>{result.explanation}</strong></p>
              : result.rows.length > 0 && <p>{t("analystNoExplanation")}</p>}
            {result.view && <p className="text-muted">{t(views[result.view])}</p>}
            <p>{t(result.truncated ? "analystTruncated" : "analystRows", { count: number(result.rows.length) })}</p>
            {result.rows.length > 0 && <div className="table-scroll"><table className="data-table">
              <thead><tr>{result.columns.map((column) => <th key={column}>{column}</th>)}</tr></thead>
              <tbody>{result.rows.map((row, i) => <tr key={i}>{row.map((cell, j) => <td key={j}>
                {cell === null ? t("unavailable") : typeof cell === "number" ? metric(cell) : cell}
              </td>)}</tr>)}</tbody>
            </table></div>}
          </>}
        </div>
      </SectionCard>
    </>
  );
}
