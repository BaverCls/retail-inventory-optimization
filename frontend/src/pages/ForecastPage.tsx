import { CalendarDays, Gauge, ShoppingBag, Target } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { CartesianGrid, ComposedChart, Line, ReferenceLine, Tooltip, XAxis, YAxis } from "recharts";
import type { ForecastDetail, ForecastPoint } from "../api/types";
import { ChartFrame, chartColors, chartTooltipStyle } from "../components/charts/ChartFrame";
import { EmptyState, KpiCard, LoadState, Notice, SectionCard, StatusBadge } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { historicalDate } from "../utils/format";
import { forecastChart, modelLabel, preferredForecastTotal, type ForecastChartRow } from "../utils/retailPresentation";

const lines = [
  { key: "actual", name: "Observed holdout sales", color: chartColors.blue, dash: undefined },
  { key: "holt_winters_evaluation", name: "Holt-Winters holdout", color: chartColors.amber, dash: undefined },
  { key: "gradient_boosting_evaluation", name: "Gradient Boosting holdout", color: chartColors.green, dash: undefined },
  { key: "holt_winters_future", name: "Holt-Winters future", color: chartColors.amber, dash: "5 4" },
  { key: "gradient_boosting_future", name: "Gradient Boosting future", color: chartColors.green, dash: "5 4" },
] as const satisfies { key: Exclude<keyof ForecastChartRow, "week">; name: string; color: string; dash?: string }[];

export function ForecastPage() {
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
    return <SectionCard title="Saved Forecasts"><LoadState resource={catalog} loading="Loading saved forecasts…" /></SectionCard>;
  }
  if (!forecasts.length) {
    return <SectionCard title="Saved Forecasts"><EmptyState>No forecasting runs are saved.</EmptyState></SectionCard>;
  }
  return (
    <>
      <SectionCard className="forecast-controls">
        <label className="field">
          <span>Target Product</span>
          <select value={selected?.product_id ?? requested ?? ""} onChange={(event) => {
            const next = new URLSearchParams(params);
            next.set("product", event.target.value);
            next.delete("horizon");
            setParams(next);
          }}>
            {!selected && <option value={requested ?? ""} disabled>No saved forecast for this product</option>}
            {forecasts.map(({ product_id, product_name }) => (
              <option key={product_id} value={product_id}>{product_name || "Product"} ({product_id})</option>
            ))}
          </select>
        </label>
        {selected && <StatusBadge tone="blue">{selected.run.horizon_weeks}-week saved horizon</StatusBadge>}
      </SectionCard>
      {!selected && <EmptyState>Choose a product with a saved forecast record.</EmptyState>}
      <LoadState resource={detail} loading="Loading forecast results…" missing="This saved forecast is unavailable." />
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
  const chart = forecastChart(detail, evaluation, future);
  const activeLines = lines.filter(({ key }) => chart.some((row) => row[key] !== null));
  const preferred = detail.models.find(({ model }) => model === detail.preferred_model);
  const total = preferredForecastTotal(detail, chart);
  const preferredLabel = detail.preferred_model ? modelLabel[detail.preferred_model] : "No preferred model";

  return (
    <>
      <div className="kpi-grid">
        <KpiCard label="Forecast Horizon" value={<>{detail.run.horizon_weeks} <small>weeks</small></>}
          icon={<CalendarDays />} detail={"Anchor week " + historicalDate(detail.run.anchor_week)} />
        <KpiCard label="Forecast Sales" value={total === null ? "Unavailable" : <>{metric(total)} <small>units</small></>}
          icon={<ShoppingBag />} detail={total === null && preferred ? "Complete preferred series unavailable" : preferredLabel} />
        <KpiCard label="MAPE" value={metric(preferred?.mape, true)} icon={<Target />} detail={preferredLabel} />
        <KpiCard label="MASE" value={metric(preferred?.mase)} icon={<Gauge />} detail={preferredLabel} />
      </div>
      <SectionCard title="Recorded Sales and Forecasts"
        subtitle={`Weekly units for ${detail.product_name || "product " + detail.product_id} · historical anchor ${historicalDate(detail.run.anchor_week)}`}
        action={activeLines.length > 0 && (
          <div className="chart-keys">
            {activeLines.map(({ key, name, color, dash }) => (
              <span className={dash ? "chart-key forecast-key" : "chart-key"} key={key}>
                <i style={dash ? { borderColor: color } : { background: color }} />{name}
              </span>
            ))}
          </div>
        )}>
        {activeLines.length ? (
          <div className="forecast-chart">
            <ChartFrame height={284} label="Observed holdout sales, holdout model estimates and model forecasts after the historical anchor.">
              <ComposedChart data={chart} margin={{ left: 0, right: 18, top: 18, bottom: 6 }}>
                <CartesianGrid vertical={false} stroke="#dbe6fa" strokeDasharray="3 4" />
                <XAxis dataKey="week" tickLine={false} tickMargin={8} tick={{ fontSize: 11 }}
                  minTickGap={22} tickFormatter={historicalDate} />
                <YAxis width={40} axisLine={false} tickLine={false} allowDecimals={false} />
                <Tooltip contentStyle={chartTooltipStyle} labelFormatter={(week) => historicalDate(String(week))}
                  formatter={(value) => metric(typeof value === "number" ? value : null) + " units"} />
                {activeLines.map(({ key, name, color, dash }) => (
                  <Line key={key} type="linear" dataKey={key} name={name} stroke={color} strokeWidth={2}
                    strokeDasharray={dash} dot={{ r: 2 }} connectNulls={false} isAnimationActive={false} />
                ))}
                {chart.some(({ week }) => week === detail.run.anchor_week) && (
                  <ReferenceLine x={detail.run.anchor_week} stroke={chartColors.red} strokeDasharray="4 4"
                    label={{ value: "Historical anchor", position: "top", fill: "#aa1924", fontSize: 11 }} />
                )}
              </ComposedChart>
            </ChartFrame>
          </div>
        ) : <EmptyState>There are no plottable sales or predictions for this saved result.</EmptyState>}
        {future.length === 0 && activeLines.length > 0 && <Notice>No future forecasts are available for this product.</Notice>}
        <p className="text-muted">The forecast horizon follows the historical reporting anchor. Observed sales can be limited by stockouts.</p>
      </SectionCard>
      <SectionCard title="Model Comparison" subtitle="Saved holdout metrics and forecast availability">
        <div className="table-scroll">
          <table className="data-table model-table">
            <thead><tr><th>Model</th><th className="numeric">MAPE</th><th className="numeric">MASE</th>
              <th>Holdout</th><th>Future forecast</th></tr></thead>
            <tbody>
              {detail.models.map((model) => {
                const evaluationCount = chart.filter((row) => row[`${model.model}_evaluation`] !== null).length;
                const futureCount = chart.filter((row) => row[`${model.model}_future`] !== null).length;
                return <tr key={model.model}>
                  <td><strong>{modelLabel[model.model]}</strong>{" "}
                    {detail.preferred_model === model.model && <StatusBadge tone="green">Preferred</StatusBadge>}</td>
                  <td className="numeric">{metric(model.mape, true)}</td>
                  <td className="numeric">{metric(model.mase)}</td>
                  <td>{assessmentLabel(model.evaluation_status, model.evaluation_reason,
                    seriesLabel(evaluationCount, detail.run.holdout_weeks, "Evaluated"))}</td>
                  <td>{assessmentLabel(model.future_status, model.future_reason,
                    seriesLabel(futureCount, detail.run.horizon_weeks, "Available"))}</td>
                </tr>;
              })}
            </tbody>
          </table>
        </div>
        {!detail.preferred_model && <Notice>No preferred model · {reasonLabel(detail.comparison_reason)}</Notice>}
        <dl className="saved-metadata">
          <div><dt>Forecast run</dt><dd>{detail.run.run_id}</dd></div>
          <div><dt>Run saved</dt><dd>{historicalDate(detail.run.created_at)}</dd></div>
          <div><dt>Holdout training period</dt><dd>{period(detail.evaluation_train_start, detail.evaluation_train_end)}</dd></div>
          <div><dt>Evaluation period</dt><dd>{period(detail.test_start, detail.test_end)}</dd></div>
          <div><dt>Usable history</dt><dd>{detail.usable_weeks} of {detail.observed_weeks} observed weeks</dd></div>
          <div><dt>Final recorded visit</dt><dd>{detail.present_at_final_visit ? "Product present" : "Product absent"}</dd></div>
        </dl>
      </SectionCard>
    </>
  );
}

function period(start: string | null, end: string | null) {
  return start && end ? historicalDate(start) + " – " + historicalDate(end) : "Unavailable";
}

function metric(value: number | null | undefined, percent = false) {
  return value == null ? "Unavailable" : value.toLocaleString("en-US", { maximumFractionDigits: percent ? 2 : 3 }) + (percent ? "%" : "");
}

function assessmentLabel(status: string, reason: string | null, success: string) {
  if (status === "ok") return success;
  const label = status === "ineligible" ? "Ineligible" : status === "failed" ? "Failed" : "Unavailable";
  return reason ? label + " · " + reasonLabel(reason) : label;
}

function seriesLabel(count: number, expected: number, complete: string) {
  if (!count) return "Series unavailable";
  return count < expected ? `Partial series · ${count} of ${expected} weeks` : complete;
}

function reasonLabel(reason: string) {
  const labels: Record<string, string> = {
    insufficient_history: "Insufficient history",
    no_observations: "No observed sales history",
    did_not_converge: "Model did not converge",
    model_failed: "A model evaluation failed",
    not_at_final_visit: "Product absent at the final visit",
    missing_anchor_week: "No observation for the anchor week",
    evaluation_failed: "Holdout evaluation failed",
    metrics_tied: "Comparable metrics tied",
    no_comparable_metrics: "No comparable metrics",
  };
  return labels[reason] ?? reason.replaceAll("_", " ");
}
