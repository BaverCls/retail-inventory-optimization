import { CalendarDays, Gauge, ShoppingBag, Target } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { CartesianGrid, ComposedChart, Line, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";
import type { ForecastDetail, ForecastPoint } from "../api/types";
import { ChartFrame, chartColors, chartTooltipStyle } from "../components/charts/ChartFrame";
import { EmptyState, KpiCard, LoadState, Notice, SectionCard, StatusBadge } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import { knownLabel, type MessageKey, type Translate } from "../i18n/messages";
import { forecastChart, modelLabel, preferredForecastTotal, type ForecastChartRow } from "../utils/retailPresentation";
import { HistoricalForecast } from "./HistoricalForecast";

const lines = [
  { key: "actual", name: "actualHoldout", color: chartColors.blue, dash: undefined },
  { key: "holt_winters_evaluation", name: "holtHoldout", color: chartColors.amber, dash: undefined },
  { key: "gradient_boosting_evaluation", name: "boostHoldout", color: chartColors.green, dash: undefined },
  { key: "holt_winters_future", name: "holtFuture", color: chartColors.amber, dash: "5 4" },
  { key: "gradient_boosting_future", name: "boostFuture", color: chartColors.green, dash: "5 4" },
] as const satisfies { key: Exclude<keyof ForecastChartRow, "week">; name: MessageKey; color: string; dash?: string }[];

export function ForecastPage() {
  const { t } = useLocale();
  const [params, setParams] = useSearchParams();
  const protocol = params.get("protocol") === "prototype" ? "prototype" : "report4";
  return (
    <>
      <SectionCard className="forecast-controls">
        <label className="field">
          <span>{t("report4Protocol")}</span>
          <select value={protocol} onChange={(event) => {
            const next = new URLSearchParams(params);
            next.set("protocol", event.target.value);
            next.delete("run");
            next.delete("horizon");
            setParams(next);
          }}>
            <option value="report4">{t("report4Title")}</option>
            <option value="prototype">{t("report4Prototype")}</option>
          </select>
        </label>
      </SectionCard>
      {protocol === "prototype" ? <PrototypeForecast /> : <HistoricalForecast />}
    </>
  );
}

function PrototypeForecast() {
  const { t, number } = useLocale();
  const [params, setParams] = useSearchParams();
  const catalog = useResource("forecasts", workspace.forecasts);
  const forecasts = catalog.state.status === "ready" ? catalog.state.data : null;
  const requested = params.get("product");
  const selected = requested === null
    ? forecasts?.find((item) => item.present_at_final_visit && item.preferred_model !== null) ?? forecasts?.[0]
    : forecasts?.find((item) => String(item.product_id) === requested);
  const detail = useResource(selected ? `${selected.product_id}:${selected.run.run_id}` : null,
    (signal) => workspace.forecast(selected!.product_id, selected!.run.run_id, signal));

  if (!forecasts) {
    return <SectionCard title={t("savedForecasts")}><LoadState resource={catalog} loading={t("loadingForecasts")} /></SectionCard>;
  }
  if (!forecasts.length) {
    return <SectionCard title={t("savedForecasts")}><EmptyState>{t("noForecastRuns")}</EmptyState></SectionCard>;
  }
  return (
    <>
      <SectionCard className="forecast-controls">
        <label className="field">
          <span>{t("targetProduct")}</span>
          <select value={selected?.product_id ?? requested ?? ""} onChange={(event) => {
            const next = new URLSearchParams(params);
            next.set("product", event.target.value);
            next.delete("horizon");
            setParams(next);
          }}>
            {!selected && <option value={requested ?? ""} disabled>{t("noProductForecast")}</option>}
            {forecasts.map(({ product_id, product_name }) => (
              <option key={product_id} value={product_id}>{product_name || t("product")} ({product_id})</option>
            ))}
          </select>
        </label>
        {selected && <StatusBadge tone="blue">{t("savedHorizon", { count: number(selected.run.horizon_weeks) })}</StatusBadge>}
      </SectionCard>
      {!selected && <EmptyState>{t("chooseForecastProduct")}</EmptyState>}
      <LoadState resource={detail} loading={t("loadingForecastResult")} missing={t("forecastGone")} />
      {detail.state.status === "ready" && <ForecastResults {...detail.state.data} />}
    </>
  );
}

function ForecastResults({
  detail, evaluation, future,
}: {
  detail: ForecastDetail;
  evaluation: ForecastPoint[];
  future: ForecastPoint[];
}) {
  const { t, number, metric, historicalDate } = useLocale();
  const chart = forecastChart(detail, evaluation, future);
  const activeLines = lines.filter(({ key }) => chart.some((row) => row[key] !== null));
  const preferred = detail.models.find(({ model }) => model === detail.preferred_model);
  const total = preferredForecastTotal(detail, chart);
  const preferredLabel = detail.preferred_model ? modelLabel[detail.preferred_model] : t("noPreferred");

  return (
    <>
      <div className="kpi-grid">
        <KpiCard label={t("forecastHorizon")} value={<>{number(detail.run.horizon_weeks)} <small>{t("weeks")}</small></>}
          icon={<CalendarDays />} detail={t("anchorWeek", { date: historicalDate(detail.run.anchor_week) })} />
        <KpiCard label={t("forecastSales")} value={total === null ? t("unavailable") : <>{metric(total)} <small>{t("units")}</small></>}
          icon={<ShoppingBag />} detail={total === null && preferred ? t("incompletePreferred") : preferredLabel} />
        <KpiCard label="MAPE" value={metric(preferred?.mape, true)} icon={<Target />} detail={preferredLabel} />
        <KpiCard label="MASE" value={metric(preferred?.mase)} icon={<Gauge />} detail={preferredLabel} />
      </div>
      <SectionCard className="forecast-series-card" title={t("salesAndForecast")}
        subtitle={t("salesForecastSubtitle", { product: detail.product_name || t("productWithId", { id: detail.product_id }), date: historicalDate(detail.run.anchor_week) })}
        action={activeLines.length > 0 && (
          <div className="chart-keys">
            {activeLines.map(({ key, name, color, dash }) => (
              <span className={dash ? "chart-key forecast-key" : "chart-key"} key={key}>
                <i style={dash ? { borderColor: color } : { background: color }} />{t(name)}
              </span>
            ))}
          </div>
        )}>
        {activeLines.length ? (
          <div className="forecast-chart">
            <ChartFrame height={284} label={t("forecastChart")}>
              <ComposedChart data={chart} margin={{ left: 0, right: 18, top: 18, bottom: 6 }}>
                <CartesianGrid vertical={false} stroke="#dbe6fa" strokeDasharray="3 4" />
                <XAxis dataKey="week" tickLine={false} tickMargin={8} tick={{ fontSize: 11 }}
                  minTickGap={22} tickFormatter={historicalDate} />
                <YAxis width={40} axisLine={false} tickLine={false} allowDecimals={false} tickFormatter={number} />
                <Tooltip contentStyle={chartTooltipStyle} isAnimationActive={false}
                  labelFormatter={(week) => historicalDate(String(week))}
                  formatter={(value) => t("unitsValue", { count: metric(typeof value === "number" ? value : null) })} />
                {activeLines.map(({ key, name, color, dash }) => (
                  <Line key={key} type="linear" dataKey={key} name={t(name)} stroke={color} strokeWidth={2}
                    strokeDasharray={dash} dot={{ r: 2 }} connectNulls={false} isAnimationActive={false} />
                ))}
                {chart.some(({ week }) => week === detail.run.anchor_week) && (
                  <ReferenceLine x={detail.run.anchor_week} stroke={chartColors.red} strokeDasharray="4 4"
                    label={{ value: t("historicalAnchor"), position: "top", fill: "#aa1924", fontSize: 11 }} />
                )}
              </ComposedChart>
            </ChartFrame>
          </div>
        ) : <EmptyState>{t(!detail.observed_weeks ? "forecastNoHistory" : detail.comparison_reason === "insufficient_history"
          ? "noForecastWithHistory" : "forecastUnavailableWithHistory", { count: number(detail.observed_weeks) })}</EmptyState>}
        {future.length === 0 && activeLines.length > 0 && <Notice>{t("noFuture")}</Notice>}
        <p className="text-muted">{t("forecastContext")}</p>
      </SectionCard>
      <SectionCard title={t("modelComparison")} subtitle={t("modelComparisonDetail")}>
        <div className="table-scroll">
          <table className="data-table model-table">
            <thead><tr><th>{t("model")}</th><th className="numeric">MAPE</th><th className="numeric">MASE</th>
              <th>{t("holdout")}</th><th>{t("futureForecast")}</th></tr></thead>
            <tbody>
              {detail.models.map((model) => {
                const evaluationCount = chart.filter((row) => row[`${model.model}_evaluation`] !== null).length;
                const futureCount = chart.filter((row) => row[`${model.model}_future`] !== null).length;
                return <tr key={model.model}>
                  <td><strong>{modelLabel[model.model]}</strong>{" "}
                    {detail.preferred_model === model.model && <StatusBadge tone="green">{t("preferred")}</StatusBadge>}</td>
                  <td className="numeric">{metric(model.mape, true)}</td>
                  <td className="numeric">{metric(model.mase)}</td>
                  <td>{assessmentLabel(t, model.evaluation_status, model.evaluation_reason,
                    seriesLabel(t, evaluationCount, detail.run.holdout_weeks, "evaluated"))}</td>
                  <td>{assessmentLabel(t, model.future_status, model.future_reason,
                    seriesLabel(t, futureCount, detail.run.horizon_weeks, "available"))}</td>
                </tr>;
              })}
            </tbody>
          </table>
        </div>
        {!detail.preferred_model && <Notice>{t("noPreferred")} · {knownLabel(t, detail.comparison_reason)}</Notice>}
        <dl className="saved-metadata">
          <div><dt>{t("forecastRun")}</dt><dd>{detail.run.run_id}</dd></div>
          <div><dt>{t("runSaved")}</dt><dd>{historicalDate(detail.run.created_at)}</dd></div>
          <div><dt>{t("trainPeriod")}</dt><dd>{period(historicalDate, detail.evaluation_train_start, detail.evaluation_train_end)}</dd></div>
          <div><dt>{t("evaluationPeriod")}</dt><dd>{period(historicalDate, detail.test_start, detail.test_end)}</dd></div>
          <div><dt>{t("usableHistory")}</dt><dd>{t("usableWeeks", { usable: number(detail.usable_weeks), observed: number(detail.observed_weeks) })}</dd></div>
          <div><dt>{t("finalRecordedVisit")}</dt><dd>{detail.present_at_final_visit ? t("presentProduct") : t("absentProduct")}</dd></div>
        </dl>
      </SectionCard>
    </>
  );
}

function period(historicalDate: (value: string | null) => string, start: string | null, end: string | null) {
  return start && end ? historicalDate(start) + " – " + historicalDate(end) : historicalDate(null);
}

function assessmentLabel(t: Translate, status: string, reason: string | null, success: string) {
  if (status === "ok") return success;
  const label = t(status === "ineligible" ? "ineligible" : status === "failed" ? "failed" : "unavailable");
  return reason ? label + " · " + knownLabel(t, reason) : label;
}

function seriesLabel(t: Translate, count: number, expected: number, complete: MessageKey) {
  if (!count) return t("seriesUnavailable");
  return count < expected ? t("partialSeries", { count, total: expected }) : t(complete);
}
