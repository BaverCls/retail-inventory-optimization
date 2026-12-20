import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import type { ForecastDetail, ForecastPoint, ModelName } from "../api/types";
import { ModelChart } from "../components/charts/ModelChart";
import { EmptyState, Figures, LoadState, Notice, Segments, Select } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import { knownLabel, type MessageKey, type Translate } from "../i18n/messages";
import { forecastChart, modelLabel, preferredForecastTotal } from "../utils/retailPresentation";
import { HistoricalForecast } from "./HistoricalForecast";

export function ForecastPage() {
  const { t } = useLocale();
  const [params, setParams] = useSearchParams();
  const protocol = params.get("protocol") === "prototype" ? "prototype" : "report4";
  const switcher = (
    <Segments label={t("report4Protocol")} value={protocol}
      options={[["report4", t("report4Title")], ["prototype", t("report4Prototype")]]}
      onChange={(value) => {
        const next = new URLSearchParams(params);
        next.set("protocol", value);
        next.delete("run");
        next.delete("horizon");
        setParams(next);
      }} />
  );
  return protocol === "prototype" ? <PrototypeForecast switcher={switcher} /> : <HistoricalForecast switcher={switcher} />;
}

function PrototypeForecast({ switcher }: { switcher: React.ReactNode }) {
  const { t, number } = useLocale();
  const [params, setParams] = useSearchParams();
  const catalog = useResource("forecasts", workspace.forecasts);
  const forecasts = catalog.state.status === "ready" ? catalog.state.data : null;
  const requested = params.get("product");
  const selected = requested === null
    ? forecasts?.find((item) => item.present_at_final_visit && item.preferred_model !== null) ?? forecasts?.[0]
    : forecasts?.find((item) => String(item.product_id) === requested);
  const detail = useResource(selected ? `forecast:${selected.product_id}:${selected.run.run_id}` : null,
    (signal) => workspace.forecast(selected!.product_id, selected!.run.run_id, signal));

  return (
    <>
      <div className="toolbar">
        {switcher}
        {forecasts && forecasts.length > 0 && (
          <div className="inline">
            <Select label={t("product")} value={selected?.product_id ?? requested ?? ""} onChange={(value) => {
              const next = new URLSearchParams(params);
              next.set("product", value);
              next.delete("horizon");
              setParams(next);
            }}>
              {!selected && <option value={requested ?? ""} disabled>{t("noProductForecast")}</option>}
              {forecasts.map(({ product_id, product_name }) => (
                <option key={product_id} value={product_id}>{product_name || t("product")} ({product_id})</option>
              ))}
            </Select>
            {selected && <span className="muted">{t("savedHorizon", { count: number(selected.run.horizon_weeks) })}</span>}
          </div>
        )}
      </div>
      <section style={{ paddingTop: 28 }}>
        <LoadState resource={catalog} loading={t("loadingForecasts")} />
        {forecasts && !forecasts.length && <EmptyState>{t("noForecastRuns")}</EmptyState>}
        {forecasts && forecasts.length > 0 && !selected && <EmptyState>{t("chooseForecastProduct")}</EmptyState>}
        <LoadState resource={detail} loading={t("loadingForecastResult")} missing={t("forecastGone")} />
        {detail.state.status === "ready" && <ForecastResults {...detail.state.data} />}
      </section>
    </>
  );
}

function ForecastResults({ detail, evaluation, future }: {
  detail: ForecastDetail;
  evaluation: ForecastPoint[];
  future: ForecastPoint[];
}) {
  const { t, number, metric, historicalDate } = useLocale();
  const [highlight, setHighlight] = useState<string | null>(null);
  const chart = forecastChart(detail, evaluation, future);
  const series = (model: ModelName) => chart.map((row) => row[`${model}_evaluation`] ?? row[`${model}_future`]);
  const plotted = chart.some((row) => row.actual !== null)
    || detail.models.some(({ model }) => series(model).some((value) => value !== null));
  const preferred = detail.models.find(({ model }) => model === detail.preferred_model);
  const total = preferredForecastTotal(detail, chart);
  const preferredLabel = detail.preferred_model ? modelLabel[detail.preferred_model] : t("noPreferred");
  const anchor = chart.findIndex(({ week }) => week === detail.run.anchor_week);
  const name = detail.product_name || t("productWithId", { id: detail.product_id });

  return (
    <>
      <h2>{t("forecastQuestion", { product: name })}</h2>
      <p className="lead">{t("forecastContext")}</p>
      <Figures items={[
        {
          label: t("forecastHorizon"), value: number(detail.run.horizon_weeks) + " " + t("weeks"),
          detail: t("anchorWeek", { date: historicalDate(detail.run.anchor_week) }),
        },
        {
          label: t("forecastSales"), value: total === null ? t("unavailable") : t("unitsValue", { count: metric(total) }),
          detail: total === null && preferred ? t("incompletePreferred") : preferredLabel,
        },
        { label: "MAPE", value: metric(preferred?.mape, true), detail: preferredLabel },
        { label: "MASE", value: metric(preferred?.mase), detail: preferredLabel },
      ]} />
      <div style={{ paddingTop: 28 }}>
        {plotted ? (
          <ModelChart weeks={chart.map(({ week }) => week)} actual={chart.map(({ actual }) => actual)}
            actualLabel={t("actualHoldout")} label={t("forecastChart")} scoreLabel={t("maseBeside")}
            selected={highlight ?? detail.preferred_model ?? detail.models[0]?.model} onSelect={setHighlight}
            models={detail.models.map(({ model, mase }) => ({
              id: model, label: modelLabel[model], values: series(model), score: metric(mase),
              note: detail.preferred_model === model ? t("preferred") : undefined,
            }))}
            marker={anchor >= 0 && future.length > 0
              ? { index: anchor, content: <><b>{t("futureForecast")}</b><br />{t("historicalAnchor")}</> } : undefined} />
        ) : <EmptyState>{t(!detail.observed_weeks ? "forecastNoHistory" : detail.comparison_reason === "insufficient_history"
          ? "noForecastWithHistory" : "forecastUnavailableWithHistory", { count: number(detail.observed_weeks) })}</EmptyState>}
        {future.length === 0 && plotted && <Notice>{t("noFuture")}</Notice>}
      </div>
      <section className="section">
        <h2>{t("modelComparison")}</h2>
        <p className="lead">{t("modelComparisonDetail")}</p>
        <div className="table-scroll">
          <table className="min-600">
            <thead><tr><th>{t("model")}</th><th className="num">MAPE</th><th className="num">MASE</th>
              <th>{t("holdout")}</th><th>{t("futureForecast")}</th></tr></thead>
            <tbody>{detail.models.map((model) => {
              const evaluationCount = chart.filter((row) => row[`${model.model}_evaluation`] !== null).length;
              const futureCount = chart.filter((row) => row[`${model.model}_future`] !== null).length;
              return (
                <tr key={model.model}>
                  <th scope="row">{modelLabel[model.model]}
                    {detail.preferred_model === model.model && <span className="sub">{t("preferred")}</span>}</th>
                  <td className="num">{metric(model.mape, true)}</td>
                  <td className="num">{metric(model.mase)}</td>
                  <td>{assessmentLabel(t, model.evaluation_status, model.evaluation_reason,
                    seriesLabel(t, evaluationCount, detail.run.holdout_weeks, "evaluated"))}</td>
                  <td>{assessmentLabel(t, model.future_status, model.future_reason,
                    seriesLabel(t, futureCount, detail.run.horizon_weeks, "available"))}</td>
                </tr>
              );
            })}</tbody>
          </table>
        </div>
        <p className="small">{detail.preferred_model ? t("preferred") + ": " + preferredLabel : t("noPreferred")}. {knownLabel(t, detail.comparison_reason)}.</p>
        <dl className="facts">
          <div><dt>{t("forecastRun")}</dt><dd>{detail.run.run_id}</dd></div>
          <div><dt>{t("runSaved")}</dt><dd>{historicalDate(detail.run.created_at)}</dd></div>
          <div><dt>{t("trainPeriod")}</dt><dd>{period(historicalDate, detail.evaluation_train_start, detail.evaluation_train_end)}</dd></div>
          <div><dt>{t("evaluationPeriod")}</dt><dd>{period(historicalDate, detail.test_start, detail.test_end)}</dd></div>
          <div><dt>{t("usableHistory")}</dt><dd>{t("usableWeeks", { usable: number(detail.usable_weeks), observed: number(detail.observed_weeks) })}</dd></div>
          <div><dt>{t("finalRecordedVisit")}</dt><dd>{detail.present_at_final_visit ? t("presentProduct") : t("absentProduct")}</dd></div>
        </dl>
      </section>
    </>
  );
}

function period(historicalDate: (value: string | null) => string, start: string | null, end: string | null) {
  return start && end ? historicalDate(start) + " – " + historicalDate(end) : historicalDate(null);
}

function assessmentLabel(t: Translate, status: string, reason: string | null, success: string) {
  if (status === "ok") return success;
  const label = t(status === "ineligible" ? "ineligible" : status === "failed" ? "failed" : "unavailable");
  return reason ? label + ": " + knownLabel(t, reason) : label;
}

function seriesLabel(t: Translate, count: number, expected: number, complete: MessageKey) {
  if (!count) return t("seriesUnavailable");
  return count < expected ? t("partialSeries", { count, total: expected }) : t(complete);
}
