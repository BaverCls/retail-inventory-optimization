import { CalendarDays, Gauge, ShoppingBag, Target } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ChartFrame,
  chartColors,
  chartTooltipStyle,
} from "../components/charts/ChartFrame";
import {
  EmptyState,
  KpiCard,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import { getForecasts } from "../data/workspace";
import type { ForecastHorizon } from "../types/forecast";
import { formatChartValue } from "../utils/chartInspection";

const horizons = [7, 14, 30] as const;

export function ForecastPage() {
  const forecasts = getForecasts();
  const [params, setParams] = useSearchParams();
  const productId = params.get("product") ?? forecasts[0].productId;
  const snapshot = forecasts.find(
    (forecast) => forecast.productId === productId,
  );
  const horizon =
    horizons.find((value) => String(value) === params.get("horizon")) ??
    horizons[0];

  function setOption(key: string, value: string) {
    const next = new URLSearchParams(params);
    next.set(key, value);
    setParams(next);
  }

  return (
    <>
      <SectionCard className="forecast-controls">
        <label className="field">
          <span>Target Product</span>
          <select
            value={productId}
            onChange={(event) => setOption("product", event.target.value)}
          >
            {!snapshot && (
              <option value={productId} disabled>
                {productId} · No saved forecast
              </option>
            )}
            {forecasts.map(({ product }) => (
              <option key={product.id} value={product.id}>
                {product.name} ({product.id})
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>Forecast Horizon</span>
          <select
            value={horizon}
            onChange={(event) => setOption("horizon", event.target.value)}
          >
            {horizons.map((value) => (
              <option key={value} value={value}>
                {value}-day forward horizon
              </option>
            ))}
          </select>
        </label>
        <StatusBadge tone="blue">Saved forecast</StatusBadge>
      </SectionCard>
      {snapshot ? (
        <ForecastResults snapshot={snapshot} horizon={horizon} />
      ) : (
        <SectionCard>
          <EmptyState>
            Choose an available product to view a saved forecast.
          </EmptyState>
        </SectionCard>
      )}
    </>
  );
}

function ForecastResults({
  snapshot,
  horizon,
}: {
  snapshot: ReturnType<typeof getForecasts>[number];
  horizon: ForecastHorizon;
}) {
  const cutoff = "D0";
  const history = snapshot.historical.slice(-14);
  const forecast = snapshot.future.slice(0, horizon);
  const chartData = [
    ...history.map((actual, index) => ({
      day:
        index === history.length - 1
          ? cutoff
          : `D−${history.length - index - 1}`,
      actual,
      forecast: index === history.length - 1 ? actual : null,
    })),
    ...forecast.map(([estimate, low, high], index) => ({
      day: `+${index + 1}d`,
      forecast: estimate,
      range: [low, high],
    })),
  ];
  const predictedDemand = forecast.reduce(
    (units, [estimate]) => units + estimate,
    0,
  );

  return (
    <>
      <div className="kpi-grid">
        <KpiCard
          label="Forecast Horizon"
          value={
            <>
              {horizon} <small>days</small>
            </>
          }
          icon={<CalendarDays />}
          detail="Daily estimates"
        />
        <KpiCard
          label="Predicted Demand"
          value={
            <>
              {predictedDemand} <small>units</small>
            </>
          }
          icon={<ShoppingBag />}
          detail="Gradient Boosting"
        />
        <KpiCard
          label="MAPE"
          value={<span className="text-green">{snapshot.mape}</span>}
          icon={<Target />}
          detail="Mean absolute percentage error"
        />
        <KpiCard
          label="MASE"
          value={snapshot.mase}
          icon={<Gauge />}
          detail="Mean absolute scaled error"
        />
      </div>
      <SectionCard
        title="Historical Demand vs. Forecasted Demand"
        subtitle={`Last ${history.length} observed days and ${horizon} forecast days for ${snapshot.product.name}`}
        action={
          <div className="chart-keys">
            <span className="chart-key">
              <i /> Historical
            </span>
            <span className="chart-key forecast-key">
              <i /> Forecast
            </span>
            <span className="chart-key range-key">
              <i /> Mock range
            </span>
          </div>
        }
      >
        <div className="forecast-chart">
          <ChartFrame
            height={284}
            label={`Daily historical and forecast demand for ${snapshot.product.name}. D0 marks the forecast cutoff.`}
          >
            <ComposedChart
              data={chartData}
              margin={{ left: 0, right: 18, top: 25, bottom: 6 }}
            >
              <CartesianGrid
                vertical={false}
                stroke="#dbe6fa"
                strokeDasharray="3 4"
              />
              <XAxis
                dataKey="day"
                tickLine={false}
                tickMargin={8}
                tick={{ fontSize: 11 }}
                minTickGap={18}
              />
              <YAxis
                width={40}
                axisLine={false}
                tickLine={false}
                allowDecimals={false}
              />
              <Tooltip
                contentStyle={chartTooltipStyle}
                formatter={(value) =>
                  formatChartValue(value as number | [number, number], {
                    unit: "units",
                  })
                }
              />
              <Area
                type="linear"
                dataKey="range"
                name="Mock range"
                fill="#dce7ff"
                stroke="none"
                isAnimationActive={false}
              />
              <Line
                type="linear"
                dataKey="actual"
                name="Historical"
                stroke={chartColors.blue}
                strokeWidth={2}
                dot={{ r: 2 }}
                isAnimationActive={false}
              />
              <Line
                type="linear"
                dataKey="forecast"
                name="Forecast"
                stroke="#3972f0"
                strokeWidth={2}
                strokeDasharray="5 4"
                dot={{ r: 2 }}
                isAnimationActive={false}
              />
              <ReferenceLine
                x={cutoff}
                stroke="#c3212d"
                strokeDasharray="4 4"
                label={{
                  value: "Forecast cutoff",
                  position: "top",
                  fill: "#aa1924",
                  fontSize: 11,
                }}
              />
            </ComposedChart>
          </ChartFrame>
        </div>
      </SectionCard>
      <SectionCard
        title="Model Comparison"
        subtitle="Saved accuracy metrics for the target product"
      >
        <div className="table-scroll">
          <table className="data-table model-table">
            <thead>
              <tr>
                <th>Model</th>
                <th className="numeric">MAPE</th>
                <th className="numeric">MASE</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>
                  <strong>Gradient Boosting</strong>
                </td>
                <td className="numeric">{snapshot.mape}</td>
                <td className="numeric">{snapshot.mase}</td>
                <td>
                  <StatusBadge tone="green">Selected</StatusBadge>
                </td>
              </tr>
              <tr>
                <td>
                  <strong>Holt-Winters</strong>
                </td>
                <td className="numeric">{snapshot.comparisonMape}</td>
                <td className="numeric">{snapshot.comparisonMase}</td>
                <td>
                  <StatusBadge>Benchmark</StatusBadge>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </SectionCard>
    </>
  );
}
