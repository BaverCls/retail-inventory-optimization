import { useSearchParams } from "react-router-dom";
import { CartesianGrid, Line, LineChart, Tooltip, XAxis, YAxis } from "recharts";
import type { Report4Horizon, Report4Metric, Report4Model, Report4Planning, Report4Point } from "../api/historicalForecast";
import { ChartFrame, chartColors, chartTooltipStyle } from "../components/charts/ChartFrame";
import { EmptyState, LoadState, SectionCard } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import type { MessageKey } from "../i18n/messages";

const modelLabels = {
  naive: "report4Naive", seasonal_naive: "report4SeasonalNaive",
  holt_winters: "report4Holt", lightgbm: "report4Lightgbm",
} as const satisfies Record<Report4Model, MessageKey>;

const chartSeries = [
  { key: "actual", label: "report4Observed", color: chartColors.blue },
  { key: "naive", label: modelLabels.naive, color: chartColors.slate },
  { key: "seasonal_naive", label: modelLabels.seasonal_naive, color: chartColors.red },
  { key: "holt_winters", label: modelLabels.holt_winters, color: chartColors.amber },
  { key: "lightgbm", label: modelLabels.lightgbm, color: chartColors.green },
] as const;
const groupLabels: Record<string, MessageKey> = {
  abc_retrospective: "report4AbcRetrospective", abc_training: "report4AbcTraining",
  stockout: "report4StockoutGroups", intermittency: "report4Intermittency",
  holt_variant: "report4HoltGroups", flagged: "report4Flagged", unflagged: "report4Unflagged",
  intermittent: "report4Intermittent", regular: "report4Regular",
  damped_holt: "report4Damped", seasonal_holt_winters: "report4SeasonalHolt",
};
const reasonLabels: Record<string, MessageKey> = {
  not_at_pretest_visit: "report4NotCandidate", insufficient_initial_history: "report4InitialHistory",
  incomplete_test_observations: "report4IncompleteTest", insufficient_origin_history: "report4OriginHistory",
  annual_observation_missing: "report4AnnualFallback", did_not_converge: "did_not_converge",
  fit_or_prediction_error: "fit_or_prediction_error", invalid_predictions: "invalid_predictions",
  numerical_fit_error: "report4NumericalFitError",
  insufficient_pooled_training: "report4PooledHistory", invalid_residuals: "report4InvalidResiduals",
  no_paired_predictions: "report4NoPairs", undefined_training_scale: "report4NoScale",
  no_positive_paired_actuals: "report4NoPositive", zero_paired_actual_total: "report4ZeroTotal",
};

export function HistoricalForecast() {
  const { t, historicalDate, number, ratio } = useLocale();
  const [params, setParams] = useSearchParams();
  const runs = useResource("report4-runs", workspace.report4Runs);
  const saved = runs.state.status === "ready" ? runs.state.data : [];
  const requestedRun = params.get("run");
  const run = requestedRun ? saved.find((item) => item.run_id === requestedRun) : saved[0];
  const detail = useResource(run?.run_id ?? null, (signal) => workspace.report4Run(run!.run_id, signal));
  const products = detail.state.status === "ready" ? detail.state.data.products : [];
  const requestedProduct = params.get("product");
  const product = requestedProduct ? products.find((item) => String(item.product_id) === requestedProduct)
    : products.find((item) => item.evaluation_eligible) ?? products.find((item) => item.planning_candidate);
  const horizon: Report4Horizon = params.get("horizon") === "4" ? 4 : 1;
  const selected = run && product ? run.run_id + ":" + product.product_id : null;
  const evaluation = useResource(selected ? selected + ":" + horizon : null,
    (signal) => workspace.report4Evaluation(run!.run_id, horizon, product!.product_id, signal));
  const planning = useResource(selected,
    (signal) => workspace.report4Planning(run!.run_id, product!.product_id, signal));

  function choose(key: string, value: string) {
    const next = new URLSearchParams(params);
    next.set(key, value);
    if (key === "run") next.delete("product");
    setParams(next);
  }

  const comparison = evaluation.state.status === "ready" ? evaluation.state.data : null;
  const common = params.get("basis") !== "available";
  const metricRows = comparison ? (common ? comparison.common_metrics : comparison.metrics) : [];
  const coverage = run?.coverage.horizons[horizon];
  return (
    <>
      <SectionCard title={t("report4Title")} subtitle={t("report4Historical")}>
        <LoadState resource={runs} loading={t("report4LoadingRuns")} />
        {runs.state.status === "ready" && !saved.length && <EmptyState>{t("report4NoRuns")}</EmptyState>}
        {saved.length > 0 && (
          <label className="field">
            <span>{t("report4Run")}</span>
            <select value={run?.run_id ?? ""} onChange={(event) => choose("run", event.target.value)}>
              {!run && <option value="" disabled>{t("report4UnknownRun")}</option>}
              {saved.map((item) => <option value={item.run_id} key={item.run_id}>
                {historicalDate(item.evaluation_start)} – {historicalDate(item.evaluation_end)} · {item.run_id.slice(0, 8)}
              </option>)}
            </select>
          </label>
        )}
        <LoadState resource={detail} loading={t("report4LoadingRun")} missing={t("report4UnknownRun")} />
      </SectionCard>
      {detail.state.status === "ready" && run && (
        <>
          <SectionCard className="forecast-controls">
            <label className="field">
              <span>{t("targetProduct")}</span>
              <select value={product?.product_id ?? ""} onChange={(event) => choose("product", event.target.value)}>
                {!product && <option value="" disabled>{t("chooseForecastProduct")}</option>}
                {products.map((item) => <option value={item.product_id} key={item.product_id}>
                  {item.product_name || t("product")} ({item.product_id})
                </option>)}
              </select>
            </label>
            <label className="field">
              <span>{t("report4EvaluationHorizon")}</span>
              <select value={horizon} onChange={(event) => choose("horizon", event.target.value)}>
                <option value="1">{t("report4OneWeek")}</option>
                <option value="4">{t("report4FourWeeks")}</option>
              </select>
            </label>
          </SectionCard>
          {product && coverage && (
            <SectionCard title={t("report4Cohort")} subtitle={t("report4CohortContext")}>
              <p>{t("report4Coverage", {
                products: number(run.coverage.evaluation_products), weeks: number(coverage.product_weeks),
                positive: ratio(coverage.product_weeks ? coverage.positive_actual_weeks / coverage.product_weeks : null),
                flagged: ratio(coverage.product_weeks ? coverage.stockout_flagged_weeks / coverage.product_weeks : null),
              })}</p>
              <p>{t("report4ProductAbc", {
                training: product.abc_training ?? t("unavailable"), retrospective: product.abc_retrospective ?? t("unavailable"),
              })}</p>
              {!product.evaluation_eligible && <EmptyState>
                {t(reasonLabels[product.exclusion_reason ?? ""] ?? "report4Unavailable")}
              </EmptyState>}
            </SectionCard>
          )}
          <LoadState resource={evaluation} loading={t("report4LoadingEvaluation")} missing={t("report4Unavailable")} />
          {comparison && (
            <>
              {!!comparison.points.length && <EvaluationChart points={comparison.points} />}
              <SectionCard title={t("report4Overall")} subtitle={t(common ? "report4CommonContext" : "report4AvailableContext")}>
                <label className="field">
                  <span>{t("report4MetricBasis")}</span>
                  <select value={common ? "common" : "available"} onChange={(event) => choose("basis", event.target.value)}>
                    <option value="common">{t("report4CommonObservations")}</option>
                    <option value="available">{t("report4AvailableObservations")}</option>
                  </select>
                </label>
                <MetricTable rows={metricRows.filter((row) => row.scope === "overall")} common={common} />
              </SectionCard>
              {product?.evaluation_eligible && <SectionCard title={t("report4ProductAccuracy")}>
                <MetricTable rows={metricRows.filter((row) => row.scope === "product")} common={common} />
              </SectionCard>}
              <Subgroups rows={metricRows} common={common} />
            </>
          )}
          <SectionCard title={t("report4Planning")} subtitle={t("report4PlanningContext")}>
            <LoadState resource={planning} loading={t("report4LoadingPlanning")} missing={t("report4Unavailable")} />
            {!product && <EmptyState>{t("chooseForecastProduct")}</EmptyState>}
            {planning.state.status === "ready" && <PlanningResults result={planning.state.data} />}
          </SectionCard>
        </>
      )}
    </>
  );
}

function MetricTable({ rows, common, group = false }: { rows: Report4Metric[]; common: boolean; group?: boolean }) {
  const { t, number, metric, ratio } = useLocale();
  const metrics = ["mae", "mase", "mape", "wape", "bias"] as const;
  if (!rows.length) return <EmptyState>{t(common ? "report4NoCommon" : "report4Unavailable")}</EmptyState>;
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead><tr>{group && <th scope="col">{t("report4Group")}</th>}<th scope="col">{t("model")}</th>
          {metrics.map((name) => <th scope="col" className="numeric" key={name}>{name.toUpperCase()}</th>)}
          <th scope="col">{t(common ? "report4CommonPairs" : "report4Paired")}</th>
          {!common && <><th scope="col">{t("report4Failed")}</th>
            <th scope="col">{t("report4Ineligible")}</th><th scope="col">{t("report4Fallback")}</th></>}
        </tr></thead>
        <tbody>{rows.map(({ model, metrics: values, group_key }) => (
          <tr key={group_key + ":" + model}>
            {group && <td>{groupLabels[group_key] ? t(groupLabels[group_key])
              : group_key === "unclassified" || group_key === "unavailable" ? t("unavailable") : group_key}</td>}
            <th scope="row">{t(modelLabels[model])}</th>
            {metrics.map((name, i) => <td className="numeric" key={name} title={values.undefined[name]
              ? t(reasonLabels[values.undefined[name]] ?? "report4Unavailable") : undefined}>
              {i < 2 ? metric(values[name]) : ratio(values[name])}
            </td>)}
            <td>{number(values.paired_count)}{!common && <> / {number(values.scheduled_count)}</>}</td>
            {!common && <><td>{number(values.failed_count)}</td><td>{number(values.ineligible_count)}</td>
              <td>{number(values.fallback_count)}</td></>}
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}

function Subgroups({ rows, common }: { rows: Report4Metric[]; common: boolean }) {
  const { t } = useLocale();
  const [params, setParams] = useSearchParams();
  const scopes = ["abc_retrospective", "abc_training", "stockout", "intermittency", "holt_variant"];
  const requested = params.get("group");
  const scope = requested && scopes.includes(requested) ? requested : scopes[0];
  return (
    <SectionCard title={t("report4Subgroups")}>
      <label className="field">
        <span>{t("report4Group")}</span>
        <select value={scope} onChange={(event) => {
          const next = new URLSearchParams(params);
          next.set("group", event.target.value);
          setParams(next);
        }}>{scopes.map((key) => <option key={key} value={key}>{t(groupLabels[key])}</option>)}</select>
      </label>
      <MetricTable rows={rows.filter((row) => row.scope === scope)} common={common} group />
    </SectionCard>
  );
}

function EvaluationChart({ points }: { points: Report4Point[] }) {
  const { t, historicalDate, metric, number } = useLocale();
  const byWeek = new Map<string, { week: string; actual: number } & Partial<Record<Report4Model, number | null>>>();
  for (const point of points) {
    const row = byWeek.get(point.target_week) ?? { week: point.target_week, actual: point.actual_units };
    row[point.model] = point.predicted_units;
    byWeek.set(point.target_week, row);
  }
  const outcomes = points.filter((point) => point.status !== "ok");
  return (
    <SectionCard className="forecast-series-card" title={t("report4EvaluationChart")}
      subtitle={t("report4EvaluationChartContext")}
      action={<div className="chart-keys">{chartSeries.map(({ key, label, color }) => (
        <span className="chart-key" key={key}><i style={{ background: color }} />{t(label)}</span>
      ))}</div>}>
      <ChartFrame height={284} label={t("report4EvaluationChart")}>
        <LineChart data={[...byWeek.values()]} margin={{ left: 0, right: 18, top: 12, bottom: 6 }}>
          <CartesianGrid vertical={false} stroke="#dbe6fa" />
          <XAxis dataKey="week" tickFormatter={historicalDate} minTickGap={24} />
          <YAxis width={42} tickFormatter={number} />
          <Tooltip contentStyle={chartTooltipStyle} isAnimationActive={false}
            labelFormatter={(week) => historicalDate(String(week))}
            formatter={(value) => t("unitsValue", { count: metric(typeof value === "number" ? value : null) })} />
          {chartSeries.map(({ key, label, color }) => <Line key={key} dataKey={key} name={t(label)}
            type="linear" stroke={color} strokeWidth={2} dot={{ r: 2 }} connectNulls={false} isAnimationActive={false} />)}
        </LineChart>
      </ChartFrame>
      {!!outcomes.length && (
        <details>
          <summary>{t("report4ModelOutcomes", { count: number(outcomes.length) })}</summary>
          <ul>{outcomes.map((point) => <li key={point.target_week + point.model}>
            {historicalDate(point.target_week)} · {t(modelLabels[point.model])} · {t(reasonLabels[point.reason ?? ""] ?? "report4Unavailable")}
          </li>)}</ul>
        </details>
      )}
    </SectionCard>
  );
}

function PlanningResults({ result }: { result: Report4Planning }) {
  const { t, historicalDate, metric, number } = useLocale();
  const { product, values } = result;
  if (product.planning_status !== "ok") {
    return <EmptyState>{t(reasonLabels[product.planning_reason ?? ""] ?? "report4Unavailable")}</EmptyState>;
  }
  return (
    <>
      <p>{t("report4PlanOrigin", { date: historicalDate(result.planning_origin), weeks: number(result.planning_horizon) })}
        {product.actual_method && <> · {t(groupLabels[product.actual_method])}</>}</p>
      <p>{t("report4PlanValues", {
        average: metric(product.forecast_week), total: metric(product.forecast_total), sigma: metric(product.sigma_week),
      })}</p>
      <p>{t(product.assortment_input_ready ? "report4AssortmentReady" : "report4AssortmentIncomplete")}</p>
      <ChartFrame height={240} label={t("report4Planning")}>
        <LineChart data={values} margin={{ left: 0, right: 18, top: 12, bottom: 6 }}>
          <CartesianGrid vertical={false} stroke="#dbe6fa" />
          <XAxis dataKey="target_week" tickFormatter={historicalDate} minTickGap={24} />
          <YAxis width={42} tickFormatter={number} />
          <Tooltip contentStyle={chartTooltipStyle} isAnimationActive={false}
            labelFormatter={(week) => historicalDate(String(week))}
            formatter={(value) => t("unitsValue", { count: metric(typeof value === "number" ? value : null) })} />
          <Line dataKey="predicted_units" name={t("report4PlanningEstimate")} stroke={chartColors.blue}
            strokeWidth={2} dot={{ r: 2 }} isAnimationActive={false} />
        </LineChart>
      </ChartFrame>
    </>
  );
}
