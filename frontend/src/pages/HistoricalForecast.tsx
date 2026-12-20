import { useState, type ReactNode } from "react";
import { useSearchParams } from "react-router-dom";
import type {
  Report4Evaluation, Report4Horizon, Report4Metric, Report4Model, Report4Planning, Report4Product,
} from "../api/historicalForecast";
import { ColumnChart } from "../components/charts/LineChart";
import { ModelChart } from "../components/charts/ModelChart";
import { EmptyState, LoadState, Segments, Select } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import type { MessageKey } from "../i18n/messages";

const modelLabels = {
  naive: "report4Naive", seasonal_naive: "report4SeasonalNaive",
  holt_winters: "report4Holt", lightgbm: "report4Lightgbm",
} as const satisfies Record<Report4Model, MessageKey>;
const models = Object.keys(modelLabels) as Report4Model[];

const scopes = {
  product: "selectedProduct", overall: "allProducts", abc_retrospective: "report4AbcRetrospective",
  abc_training: "report4AbcTraining", stockout: "report4StockoutGroups",
  intermittency: "report4Intermittency", holt_variant: "report4HoltGroups",
} as const satisfies Record<string, MessageKey>;
type Scope = keyof typeof scopes;

const groupLabels: Record<string, MessageKey> = {
  flagged: "report4Flagged", unflagged: "report4Unflagged",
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

/** The model with the lowest mean absolute error among scored rows. */
function lowestError(rows: Report4Metric[]) {
  const scored = rows.filter((row) => row.metrics.mae !== null);
  return scored.length ? scored.reduce((a, b) => b.metrics.mae! < a.metrics.mae! ? b : a) : null;
}

export function HistoricalForecast({ switcher }: { switcher: ReactNode }) {
  const { t, historicalDate, number, ratio, rounded, share } = useLocale();
  const [params, setParams] = useSearchParams();
  const runs = useResource("report4-runs", workspace.report4Runs);
  const saved = runs.state.status === "ready" ? runs.state.data : [];
  const requestedRun = params.get("run");
  const run = requestedRun ? saved.find((item) => item.run_id === requestedRun) : saved[0];
  const detail = useResource(run ? "report4-run:" + run.run_id : null, (signal) => workspace.report4Run(run!.run_id, signal));
  const products = detail.state.status === "ready" ? detail.state.data.products : [];
  const requestedProduct = params.get("product");
  const product = requestedProduct ? products.find((item) => String(item.product_id) === requestedProduct)
    : products.find((item) => item.evaluation_eligible) ?? products.find((item) => item.planning_candidate);
  const horizon: Report4Horizon = params.get("horizon") === "4" ? 4 : 1;
  const selected = run && product ? run.run_id + ":" + product.product_id : null;
  const evaluation = useResource(selected && "report4-evaluation:" + selected + ":" + horizon,
    (signal) => workspace.report4Evaluation(run!.run_id, horizon, product!.product_id, signal));
  const planning = useResource(selected && "report4-planning:" + selected,
    (signal) => workspace.report4Planning(run!.run_id, product!.product_id, signal));

  function choose(key: string, value: string) {
    const next = new URLSearchParams(params);
    next.set(key, value);
    if (key === "run") next.delete("product");
    setParams(next);
  }

  const comparison = evaluation.state.status === "ready" ? evaluation.state.data : null;
  const common = params.get("basis") !== "available";
  const requestedScope = params.get("group") ?? "";
  const scope: Scope = Object.hasOwn(scopes, requestedScope) ? requestedScope as Scope : "product";
  const rows = (comparison ? (common ? comparison.common_metrics : comparison.metrics) : [])
    .filter((row) => row.scope === scope);
  const coverage = run?.coverage.horizons[horizon];
  const overall = lowestError((comparison?.common_metrics ?? []).filter((row) => row.scope === "overall"));
  const part = (count: number) => ratio(coverage?.product_weeks ? count / coverage.product_weeks : null);

  return (
    <>
      <div className="toolbar">
        {switcher}
        {detail.state.status === "ready" && (
          <div className="inline">
            <Select label={t("product")} value={product?.product_id ?? ""} onChange={(value) => choose("product", value)}>
              {!product && <option value="" disabled>{t("chooseForecastProduct")}</option>}
              {products.map((item) => <option value={item.product_id} key={item.product_id}>
                {item.product_name || t("product")} ({item.product_id})
              </option>)}
            </Select>
            <Segments label={t("report4EvaluationHorizon")} caption={t("report4EvaluationHorizon")} value={String(horizon)}
              onChange={(value) => choose("horizon", value)}
              options={[["1", t("report4OneWeek")], ["4", t("report4FourWeeks")]]} />
          </div>
        )}
      </div>
      <section style={{ paddingTop: 28 }}>
        <LoadState resource={runs} loading={t("report4LoadingRuns")} />
        {runs.state.status === "ready" && !saved.length && <EmptyState>{t("report4NoRuns")}</EmptyState>}
        {saved.length > 0 && !run && <EmptyState>{t("report4UnknownRun")}</EmptyState>}
        <LoadState resource={detail} loading={t("report4LoadingRun")} missing={t("report4UnknownRun")} />
        {detail.state.status === "ready" && (product
          ? <ProductEvaluation key={product.product_id} product={product} evaluation={comparison} horizon={horizon} />
          : <EmptyState>{t("chooseForecastProduct")}</EmptyState>)}
        <LoadState resource={evaluation} loading={t("report4LoadingEvaluation")} missing={t("report4Unavailable")} />
      </section>
      {comparison && run && (
        <section className="section">
          <h2>{t("errorQuestion")}</h2>
          <p className="lead">{overall ? t("overallFinding", {
            model: t(modelLabels[overall.model]), mae: rounded(overall.metrics.mae!, 2), bias: share(overall.metrics.bias),
          }) : t("report4NoCommon")}</p>
          <div className="toolbar">
            <Select label={t("report4Group")} value={scope} onChange={(value) => choose("group", value)}>
              {Object.entries(scopes).map(([key, label]) => <option key={key} value={key}>{t(label)}</option>)}
            </Select>
            <Segments label={t("report4MetricBasis")} value={common ? "common" : "available"}
              onChange={(value) => choose("basis", value)}
              options={[["common", t("report4CommonObservations")], ["available", t("report4AvailableObservations")]]} />
          </div>
          <MetricTable rows={rows} common={common} />
          <p className="small">{t(common ? "report4CommonContext" : "report4AvailableContext")} {t("metricGuide")}</p>
          {coverage && <p className="small">{t("report4CohortContext")} {t("report4Coverage", {
            products: number(run.coverage.evaluation_products), weeks: number(coverage.product_weeks),
            positive: part(coverage.positive_actual_weeks), flagged: part(coverage.stockout_flagged_weeks),
          })}</p>}
        </section>
      )}
      {product && (
        <section className="section">
          <h2>{t("report4Planning")}</h2>
          <LoadState resource={planning} loading={t("report4LoadingPlanning")} missing={t("report4Unavailable")} />
          {planning.state.status === "ready" && <PlanningForecast result={planning.state.data} />}
        </section>
      )}
      {saved.length > 0 && (
        <div className="inline" style={{ marginTop: 32 }}>
          <Select label={t("report4Run")} value={run?.run_id ?? ""} onChange={(value) => choose("run", value)}>
            {!run && <option value="" disabled>{t("report4UnknownRun")}</option>}
            {saved.map((item) => <option value={item.run_id} key={item.run_id}>
              {historicalDate(item.evaluation_start)} – {historicalDate(item.evaluation_end)} ({item.run_id.slice(0, 8)})
            </option>)}
          </Select>
          <span className="small" style={{ margin: 0 }}>{t("report4Historical")}</span>
        </div>
      )}
    </>
  );
}

function ProductEvaluation({ product, evaluation, horizon }: {
  product: Report4Product;
  evaluation: Report4Evaluation | null;
  horizon: Report4Horizon;
}) {
  const { t, historicalDate, number, rounded } = useLocale();
  const [highlight, setHighlight] = useState<string | null>(null);
  const name = product.product_name || t("productWithId", { id: product.product_id });
  const scores = (evaluation?.common_metrics ?? []).filter((row) => row.scope === "product");
  const best = lowestError(scores);
  const points = evaluation?.points ?? [];
  const weeks = [...new Set(points.map((point) => point.target_week))].sort();
  const outcomes = points.filter((point) => point.status !== "ok");
  const maeOf = (model: Report4Model) => scores.find((row) => row.model === model)?.metrics.mae ?? null;
  return (
    <>
      <h2>{t("forecastQuestion", { product: name })}</h2>
      <p className="lead">
        {!product.evaluation_eligible
          ? t("notEvaluated") + " " + t(reasonLabels[product.exclusion_reason ?? ""] ?? "report4Unavailable") + " "
          : evaluation && (best ? t("productFinding", {
            model: t(modelLabels[best.model]), mae: rounded(best.metrics.mae!, 1), weeks: horizon,
          }) : t("report4NoCommon")) + " "}
        {t("report4ProductAbc", {
          training: product.abc_training ?? t("unavailable"), retrospective: product.abc_retrospective ?? t("unavailable"),
        })}
      </p>
      {points.length > 0 && (
        <ModelChart weeks={weeks} label={t("report4EvaluationChartContext")} actualLabel={t("report4Observed")}
          actual={weeks.map((week) => points.find((point) => point.target_week === week)?.actual_units ?? null)}
          selected={highlight ?? best?.model ?? "holt_winters"} onSelect={setHighlight} scoreLabel={t("maeBeside")}
          models={models.map((model) => {
            const byWeek = new Map(points.filter((point) => point.model === model).map((point) => [point.target_week, point.predicted_units]));
            const mae = maeOf(model);
            return {
              id: model, label: t(modelLabels[model]), values: weeks.map((week) => byWeek.get(week) ?? null),
              score: mae === null ? t("unavailable") : rounded(mae, 1),
              note: best?.model === model ? t("lowestError") : undefined,
            };
          })} />
      )}
      {outcomes.length > 0 && (
        <details>
          <summary>{t("report4ModelOutcomes", { count: number(outcomes.length) })}</summary>
          <ul>{outcomes.map((point) => <li key={point.target_week + point.model}>
            {historicalDate(point.target_week)}, {t(modelLabels[point.model])}: {t(reasonLabels[point.reason ?? ""] ?? "report4Unavailable")}
          </li>)}</ul>
        </details>
      )}
    </>
  );
}

function MetricTable({ rows, common }: { rows: Report4Metric[]; common: boolean }) {
  const { t, number, metric, ratio } = useLocale();
  const metrics = ["mae", "mase", "mape", "wape", "bias"] as const;
  const grouped = rows.some((row) => row.scope !== "product" && row.scope !== "overall");
  if (!rows.length) return <EmptyState>{t(common ? "report4NoCommon" : "report4Unavailable")}</EmptyState>;
  return (
    <div className="table-scroll" style={{ marginTop: 10 }}>
      <table className="min-800">
        <thead><tr>{grouped && <th scope="col">{t("report4Group")}</th>}<th scope="col">{t("model")}</th>
          {metrics.map((name) => <th scope="col" className="num" key={name}>{name === "bias" ? t("bias") : name.toUpperCase()}</th>)}
          <th scope="col" className="num">{t(common ? "report4CommonPairs" : "report4Paired")}</th>
          {!common && <><th scope="col" className="num">{t("report4Failed")}</th>
            <th scope="col" className="num">{t("report4Ineligible")}</th><th scope="col" className="num">{t("report4Fallback")}</th></>}
        </tr></thead>
        <tbody>{rows.map(({ model, metrics: values, group_key }) => (
          <tr key={group_key + ":" + model}>
            {grouped && <td>{groupLabels[group_key] ? t(groupLabels[group_key])
              : group_key === "unclassified" || group_key === "unavailable" ? t("unavailable") : group_key}</td>}
            <th scope="row">{t(modelLabels[model])}</th>
            {metrics.map((name, i) => <td className="num" key={name} title={values.undefined[name]
              ? t(reasonLabels[values.undefined[name]] ?? "report4Unavailable") : undefined}>
              {i < 2 ? metric(values[name]) : ratio(values[name])}
            </td>)}
            <td className="num">{number(values.paired_count)}{!common && <> / {number(values.scheduled_count)}</>}</td>
            {!common && <><td className="num">{number(values.failed_count)}</td><td className="num">{number(values.ineligible_count)}</td>
              <td className="num">{number(values.fallback_count)}</td></>}
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}

function PlanningForecast({ result }: { result: Report4Planning }) {
  const { t, historicalDate, metric, number, rounded, shortDate } = useLocale();
  const { product, values } = result;
  if (product.planning_status !== "ok") {
    return <EmptyState>{t(reasonLabels[product.planning_reason ?? ""] ?? "report4Unavailable")}</EmptyState>;
  }
  return (
    <>
      <p className="lead">
        {t("report4PlanValues", {
          average: metric(product.forecast_week), total: metric(product.forecast_total), sigma: metric(product.sigma_week),
        })}{" "}
        {product.actual_method && t("method", { method: t(groupLabels[product.actual_method]) }) + " "}
        {t(product.assortment_input_ready ? "report4AssortmentReady" : "report4AssortmentIncomplete")}
      </p>
      <ColumnChart label={t("report4PlanningEstimate")} items={values.map((item) => ({
        key: item.target_week, label: shortDate(item.target_week), value: item.predicted_units, text: rounded(item.predicted_units, 1),
      }))} />
      <p className="small">{t("report4PlanningContext")} {t("report4PlanOrigin", {
        date: historicalDate(result.planning_origin), weeks: number(result.planning_horizon),
      })}</p>
    </>
  );
}
