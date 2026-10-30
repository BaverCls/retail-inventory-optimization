import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  CalendarDays,
  ChartNoAxesCombined,
  Clock3,
  Info,
  Package,
  RefreshCw,
  Scale,
  SlidersHorizontal,
} from "lucide-react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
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
import { ChartExplorer } from "../components/charts/ChartExplorer";
import {
  KpiCard,
  Notice,
  PageHeader,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import { forecastCategories, forecastSnapshots } from "../data/mock/forecast";
import type { ForecastHorizon, ForecastSnapshot } from "../types/forecast";
import "./forecast.css";

function chartData(snapshot: ForecastSnapshot, horizon: ForecastHorizon) {
  return [
    ...snapshot.historical.map((actual, index) => ({
      label: `Oct ${index + 1}`,
      actual,
      forecast: null,
      range: null as [number, number] | null,
    })),
    ...snapshot.future
      .slice(0, horizon)
      .map(([forecast, lower, upper], index) => ({
        label: `Nov ${index + 1}`,
        actual: null,
        forecast,
        range: [lower, upper] as [number, number],
      })),
  ];
}

function ForecastChart({
  snapshot,
  horizon,
  ticks,
}: {
  snapshot: ForecastSnapshot;
  horizon: ForecastHorizon;
  ticks: string[];
}) {
  const [forecastOnly, setForecastOnly] = useState(false);
  const [selectedDate, setSelectedDate] = useState("Nov 1");
  const allPoints = chartData(snapshot, horizon);
  const points = forecastOnly
    ? allPoints.slice(snapshot.historical.length)
    : allPoints;
  const dateIndex = points.findIndex((point) => point.label === selectedDate);
  const series = [
    ...(!forecastOnly
      ? [
          {
            key: "actual",
            label: "Historical demand",
            color: chartColors.blue,
            unit: "units",
          },
        ]
      : []),
    {
      key: "forecast",
      label: "Forecast demand",
      color: "#2d6de3",
      unit: "units",
    },
    {
      key: "range",
      label: "Prediction range",
      color: "#90aff5",
      unit: "units",
    },
  ];
  return (
    <>
      <div className="forecast-chart-view">
        <div
          className="segmented"
          role="group"
          aria-label="Demand chart date range"
        >
          <button
            type="button"
            aria-pressed={!forecastOnly}
            onClick={() => setForecastOnly(false)}
          >
            All dates
          </button>
          <button
            type="button"
            aria-pressed={forecastOnly}
            onClick={() => setForecastOnly(true)}
          >
            Forecast only
          </button>
        </div>
        <span className="text-muted">
          {points.length} daily points · choose a date to inspect exact values
        </span>
      </div>
      <ChartExplorer
        key={`${snapshot.productId}-${forecastOnly}`}
        data={points}
        series={series}
        title="Demand forecast"
        pointLabel="Date"
        selectedIndex={
          dateIndex >= 0
            ? dateIndex
            : forecastOnly
              ? 0
              : snapshot.historical.length
        }
        onSelect={(index) => setSelectedDate(points[index].label)}
        exportName={`forecast-${snapshot.productId}-${horizon}d.csv`}
      >
        {({ selectedLabel, isVisible, onChartClick }) => (
          <ChartFrame
            height={335}
            label={`Historical and ${horizon}-day forecast demand for ${snapshot.productName}`}
          >
            <ComposedChart
              data={points}
              onClick={onChartClick}
              accessibilityLayer
              margin={{ top: 30, right: 18, bottom: 6, left: -18 }}
            >
              <CartesianGrid vertical={false} stroke="#e8edf6" />
              <XAxis
                dataKey="label"
                ticks={ticks.filter((tick) =>
                  points.some((point) => point.label === tick),
                )}
                tick={{ fontSize: 11, fill: "#64748b" }}
                axisLine={false}
                tickLine={false}
                minTickGap={18}
              />
              <YAxis
                tick={{ fontSize: 11, fill: "#64748b" }}
                axisLine={false}
                tickLine={false}
                allowDecimals={false}
              />
              <Tooltip
                contentStyle={chartTooltipStyle}
                filterNull
                formatter={(value, name) => [
                  Array.isArray(value)
                    ? `${value[0]}–${value[1]} units`
                    : `${value} units`,
                  name,
                ]}
              />
              <ReferenceArea
                x1={forecastOnly ? "Nov 1" : "Oct 31"}
                x2={`Nov ${horizon}`}
                fill="#f2f6ff"
                fillOpacity={1}
              />
              <Area
                type="linear"
                dataKey="range"
                name="Prediction range"
                hide={!isVisible("range")}
                fill="#b8ceff"
                fillOpacity={0.45}
                stroke="#90aff5"
                strokeDasharray="2 3"
                isAnimationActive={false}
              />
              <Line
                type="linear"
                dataKey="actual"
                name="Historical demand"
                hide={forecastOnly || !isVisible("actual")}
                stroke={chartColors.blue}
                strokeWidth={2.3}
                dot={false}
                activeDot={{ r: 5 }}
                isAnimationActive={false}
              />
              <Line
                type="linear"
                dataKey="forecast"
                name="Forecast demand"
                hide={!isVisible("forecast")}
                stroke="#2d6de3"
                strokeWidth={2.3}
                strokeDasharray="5 4"
                dot={{ r: 3, fill: "#fff", strokeWidth: 2 }}
                activeDot={{ r: 5 }}
                isAnimationActive={false}
              />
              {!forecastOnly && (
                <ReferenceLine
                  x="Oct 31"
                  stroke={chartColors.blue}
                  strokeDasharray="4 3"
                  label={{
                    value: "Forecast cutoff · Oct 31",
                    position: "insideTopRight",
                    fill: chartColors.blue,
                    fontSize: 10,
                  }}
                />
              )}
              <ReferenceLine
                x={selectedLabel}
                stroke="#607490"
                strokeDasharray="2 3"
              />
            </ComposedChart>
          </ChartFrame>
        )}
      </ChartExplorer>
    </>
  );
}

export function ForecastPage() {
  const [params, setParams] = useSearchParams();
  const productId = params.get("product") ?? forecastSnapshots[0].productId;
  const requestedCategory = params.get("category") ?? "All Categories";
  const requestedHorizon = Number(params.get("horizon"));
  const horizon: ForecastHorizon =
    requestedHorizon === 14 || requestedHorizon === 30 ? requestedHorizon : 7;
  const [notice, setNotice] = useState("");
  const [viewRevision, setViewRevision] = useState(0);
  const snapshot = forecastSnapshots.find(
    (item) => item.productId === productId,
  );
  const category =
    forecastCategories.includes(requestedCategory) &&
    (requestedCategory === "All Categories" ||
      snapshot?.category === requestedCategory)
      ? requestedCategory
      : "All Categories";
  const options = forecastSnapshots.filter(
    (item) => category === "All Categories" || item.category === category,
  );
  const ticks = [
    "Oct 1",
    "Oct 7",
    "Oct 14",
    "Oct 21",
    "Oct 31",
    "Nov 1",
    ...(horizon === 7
      ? ["Nov 4", "Nov 7"]
      : horizon === 14
        ? ["Nov 7", "Nov 14"]
        : ["Nov 10", "Nov 20", "Nov 30"]),
  ];

  function changeProduct(value: string) {
    const next = new URLSearchParams(params);
    next.set("product", value);
    if (
      requestedCategory !== "All Categories" &&
      forecastSnapshots.find((item) => item.productId === value)?.category !==
        requestedCategory
    )
      next.delete("category");
    setParams(next, { replace: true });
    setNotice("");
  }

  function changeCategory(value: string) {
    const next = new URLSearchParams(params);
    if (value === "All Categories") next.delete("category");
    else next.set("category", value);
    if (value !== "All Categories" && snapshot?.category !== value) {
      const first = forecastSnapshots.find((item) => item.category === value);
      if (first) next.set("product", first.productId);
    }
    setParams(next, { replace: true });
    setNotice("");
  }

  function changeHorizon(value: ForecastHorizon) {
    const next = new URLSearchParams(params);
    next.set("horizon", String(value));
    setParams(next, { replace: true });
    setNotice("");
  }

  if (!snapshot) {
    return (
      <div className="forecast-page">
        <PageHeader
          title="Demand Forecast"
          description="Inspect historical demand and saved product forecasts."
        />
        <SectionCard
          title="Forecast unavailable for this product"
          subtitle={`No saved forecast is available for ${productId}. Choose one of the ${forecastSnapshots.length} available products to inspect its data.`}
        >
          <label className="field">
            <span className="field-label">Available Product Forecasts</span>
            <select
              value=""
              onChange={(event) => changeProduct(event.target.value)}
            >
              <option value="" disabled>
                Choose a product
              </option>
              {forecastSnapshots.map((item) => (
                <option key={item.productId} value={item.productId}>
                  {item.productId} — {item.productName}
                </option>
              ))}
            </select>
          </label>
          <Link
            className="inline-link forecast-context-link"
            to={`/products?product=${encodeURIComponent(productId)}`}
          >
            Return to product details <ArrowRight size={14} />
          </Link>
        </SectionCard>
      </div>
    );
  }
  const metrics = snapshot.metrics[horizon];

  return (
    <div className="forecast-page">
      <PageHeader
        title="Demand Forecast"
        description="Analyze historical demand and product-level demand forecasts."
        actions={
          <div className="forecast-refresh">
            <div>
              <span className="text-muted">Forecast snapshot</span>
              <strong>Oct 31, 2024 · 06:00 UTC</strong>
            </div>
            <button
              className="btn btn-primary"
              onClick={() => {
                const next = new URLSearchParams(params);
                next.delete("category");
                next.set("horizon", "7");
                setParams(next, { replace: true });
                setViewRevision((value) => value + 1);
                setNotice(
                  "Forecast view reset to all dates, all series, and a 7-day horizon. Your selected product is retained.",
                );
              }}
            >
              <RefreshCw size={15} />
              Reset View
            </button>
          </div>
        }
      />
      {notice && <Notice>{notice}</Notice>}

      <SectionCard className="forecast-controls-card">
        <div className="forecast-controls">
          <label className="field">
            <span className="field-label">Target Product SKU</span>
            <select
              value={productId}
              onChange={(event) => changeProduct(event.target.value)}
            >
              {options.map((item) => (
                <option key={item.productId} value={item.productId}>
                  {item.productId} — {item.productName}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span className="field-label">Category</span>
            <select
              value={category}
              onChange={(event) => changeCategory(event.target.value)}
            >
              {forecastCategories.map((item) => (
                <option key={item}>{item}</option>
              ))}
            </select>
          </label>
          <div className="forecast-dates">
            <CalendarDays size={18} />
            <div>
              <strong>
                Oct 1 – Oct 31, 2024 <span className="text-muted">/</span>{" "}
                <span className="text-blue">Nov 1 – Nov {horizon}, 2024</span>
              </strong>
              <span>Historical (31d) + Forecast ({horizon}d)</span>
            </div>
          </div>
          <div className="forecast-horizons">
            <span className="field-label">Forecast Horizon</span>
            <div
              className="segmented"
              role="group"
              aria-label="Forecast horizon"
            >
              {([7, 14, 30] as const).map((days) => (
                <button
                  key={days}
                  className={horizon === days ? "active" : ""}
                  aria-pressed={horizon === days}
                  onClick={() => changeHorizon(days)}
                >
                  {days} Days
                </button>
              ))}
            </div>
          </div>
          <p className="forecast-availability text-muted">
            {forecastSnapshots.length} saved product forecasts available.{" "}
            <Link to={`/products?product=${productId}`}>
              View selected product
            </Link>
          </p>
        </div>
      </SectionCard>

      <SectionCard
        title="Historical vs. Projected Demand"
        subtitle={`Daily demand for ${snapshot.productName} · units per day`}
        className="forecast-main-chart"
      >
        <ForecastChart
          key={viewRevision}
          snapshot={snapshot}
          horizon={horizon}
          ticks={ticks}
        />
        <div className="forecast-chart-caption">
          <span>Historical period: October 2024</span>
          <span className="text-blue">
            Forecast period: Nov 1 – Nov {horizon}
          </span>
        </div>
      </SectionCard>

      <div className="kpi-grid forecast-kpis">
        <KpiCard
          label="Forecast Horizon"
          value={`${horizon} Days`}
          icon={<Clock3 size={18} />}
          detail={
            <>
              <span className="text-blue">●</span> Daily steps · Nov 1 – Nov{" "}
              {horizon}
            </>
          }
        />
        <KpiCard
          label="Total Predicted Demand"
          value={`${metrics.total} Units`}
          icon={<Package size={18} />}
          tone="green"
          badge={
            <StatusBadge
              tone={metrics.change.startsWith("−") ? "neutral" : "green"}
            >
              {metrics.change} vs. prior
            </StatusBadge>
          }
          detail={`Avg: ${metrics.average} u/day · Peak: ${metrics.peak} u/day`}
        />
        <KpiCard
          label="Model MAPE"
          value={snapshot.mape}
          icon={<ChartNoAxesCombined size={18} />}
          badge={<StatusBadge tone="green">Evaluation result</StatusBadge>}
          detail="Mean absolute percentage error"
        />
        <KpiCard
          label="Model MASE"
          value={snapshot.mase}
          icon={<Scale size={18} />}
          badge={<StatusBadge tone="green">Below 1.0</StatusBadge>}
          detail="Mean absolute scaled error"
        />
      </div>

      <div className="grid-two forecast-bottom-grid">
        <SectionCard
          title="Model Comparison"
          subtitle="Evaluation across candidate forecasting approaches for the current product."
          action={<SlidersHorizontal size={18} className="text-muted" />}
        >
          <div className="table-scroll">
            <table className="data-table forecast-model-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th>MAPE</th>
                  <th>MASE</th>
                  <th>Window</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr className="forecast-selected-row">
                  <td>
                    <strong>Gradient Boosting</strong>
                    <small className="text-blue">Primary estimator</small>
                  </td>
                  <td className="text-green">
                    <strong>{snapshot.mape}</strong>
                  </td>
                  <td className="text-green">
                    <strong>{snapshot.mase}</strong>
                  </td>
                  <td>90 days</td>
                  <td>
                    <StatusBadge tone="green">Selected</StatusBadge>
                  </td>
                </tr>
                <tr>
                  <td>
                    <strong>Holt-Winters</strong>
                    <small className="text-muted">
                      Triple exponential smoothing
                    </small>
                  </td>
                  <td>{snapshot.comparisonMape}</td>
                  <td>{snapshot.comparisonMase}</td>
                  <td>60 days</td>
                  <td>
                    <StatusBadge>Compared</StatusBadge>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="info-strip forecast-model-note">
            <Info size={16} />
            <span>
              Supports comparative evaluation across candidate forecasting
              models for each product.
            </span>
          </div>
        </SectionCard>

        <SectionCard
          title="Multi-Product Forecast Summary"
          subtitle="Forecast demand and change across the selected product group."
          action={
            <Link className="text-link" to={`/products?product=${productId}`}>
              View products <ArrowRight size={14} />
            </Link>
          }
        >
          <div className="table-scroll">
            <table className="data-table forecast-summary-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Prior {horizon}d</th>
                  <th>{horizon}d Forecast</th>
                  <th>Change</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {options.map((item) => (
                  <tr
                    key={item.productId}
                    className={
                      item.productId === productId
                        ? "forecast-selected-row"
                        : ""
                    }
                  >
                    <td>
                      <button
                        className="forecast-product-button"
                        aria-pressed={item.productId === productId}
                        onClick={() => changeProduct(item.productId)}
                      >
                        <strong>{item.productId}</strong>
                        <small>{item.productName}</small>
                      </button>
                    </td>
                    <td>{item.metrics[horizon].prior} u</td>
                    <td>
                      <strong>{item.metrics[horizon].total} u</strong>
                    </td>
                    <td
                      className={
                        item.metrics[horizon].change.startsWith("−")
                          ? "text-muted"
                          : "text-green"
                      }
                    >
                      {item.metrics[horizon].change}
                    </td>
                    <td>
                      <StatusBadge
                        tone={item.productId === "P-105" ? "neutral" : "green"}
                      >
                        {item.productId === "P-105"
                          ? "Moderate"
                          : "High confidence"}
                      </StatusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="forecast-summary-footer">
            {options.length} products in this view{" "}
            <span className="text-muted">
              Select a product to inspect its forecast
            </span>
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
