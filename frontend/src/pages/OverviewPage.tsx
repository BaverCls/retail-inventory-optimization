import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowDown,
  ArrowRight,
  ArrowUp,
  Banknote,
  ClipboardCheck,
  Download,
  TrendingDown,
  TriangleAlert,
} from "lucide-react";
import {
  KpiCard,
  PageHeader,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import {
  InventoryBadge,
  ProductLabel,
} from "../components/common/ProductLabel";
import {
  ForecastSummaryChart,
  SalesTrendChart,
} from "../components/charts/OverviewCharts";
import {
  inventoryHealth,
  overviewForecast,
  overviewPriority,
  overviewSnapshots,
  overviewTopProducts,
} from "../data/mock/overview";
import { downloadCsv } from "../utils/export";
import { money } from "../utils/format";
import "./overview.css";

export function OverviewPage() {
  const [params, setParams] = useSearchParams();
  const snapshot =
    overviewSnapshots.find((item) => item.id === params.get("period")) ??
    overviewSnapshots[0];
  const exportSummary = () =>
    downloadCsv(
      `demo-overview-${snapshot.id}.csv`,
      ["Metric", "Value", "Period"],
      [
        ["Total sales", snapshot.sales, snapshot.label],
        ["Inventory value", 74200, "Current"],
        ["Low stock products", 5, "Current"],
        ["Estimated lost sales", 8420, "Baseline scenario"],
      ],
    );
  return (
    <div className="overview-page">
      <PageHeader
        eyebrow="Operational analytics / Overview"
        title="Overview"
        description="Monitor sales, inventory health, demand forecasts, and replenishment recommendations."
        actions={
          <div className="overview-actions">
            <div
              className="segmented"
              role="group"
              aria-label="Sales reporting period"
            >
              {overviewSnapshots.map((item) => (
                <button
                  key={item.id}
                  aria-pressed={snapshot.id === item.id}
                  onClick={() => setParams({ period: item.id })}
                >
                  {item.label}
                </button>
              ))}
            </div>
            <button className="btn btn-ghost" onClick={exportSummary}>
              <Download size={14} />
              Export Summary
            </button>
          </div>
        }
      />
      <div className="kpi-grid overview-kpis">
        <KpiCard
          label={`Total Sales (${snapshot.period})`}
          value={money(snapshot.sales)}
          icon={<Banknote />}
          badge={
            <StatusBadge tone="green">
              <ArrowUp size={12} />
              {snapshot.change} vs. previous
            </StatusBadge>
          }
          detail="Sales reporting view"
        />
        <KpiCard
          label="Inventory Value"
          value={money(74200)}
          icon={<ClipboardCheck />}
          detail={
            <span className="overview-inventory-value">
              <span>Current inventory snapshot</span>
              <span className="progress-track">
                <span className="progress-fill" style={{ width: "91.1%" }} />
              </span>
            </span>
          }
        />
        <KpiCard
          label="Low Stock Products"
          value="5 items"
          tone="red"
          icon={<TriangleAlert />}
          badge={
            <StatusBadge tone="red" dot>
              2 additional critical items
            </StatusBadge>
          }
          detail="26 active products"
        />
        <KpiCard
          label="Estimated Lost Sales"
          value={money(8420)}
          tone="green"
          icon={<TrendingDown />}
          badge={
            <StatusBadge tone="green">
              <ArrowDown size={12} />
              -14.3% vs. prior
            </StatusBadge>
          }
          detail="Baseline scenario"
        />
      </div>
      <div className="overview-top-grid">
        <SectionCard
          title={snapshot.title}
          subtitle="Historical sales, smoothed trend, and the previous reporting period."
          action={
            <div className="overview-chart-metrics">
              <span>
                Daily / period avg.<strong>{money(snapshot.average)}</strong>
              </span>
              <span>
                Peak sales
                <strong className="text-blue">{money(snapshot.peak)}</strong>
              </span>
            </div>
          }
        >
          <SalesTrendChart key={snapshot.id} data={snapshot.trend} />
          <div className="overview-chart-footer">
            <span>Reporting period: {snapshot.label}</span>
            <button
              className="text-link"
              onClick={() =>
                downloadCsv(
                  `demo-sales-${snapshot.id}.csv`,
                  [
                    "Period",
                    "Actual sales",
                    "Moving average",
                    "Previous period",
                  ],
                  snapshot.trend.map((point) => [
                    point.label,
                    Number(point.actual),
                    Number(point.average),
                    Number(point.previous),
                  ]),
                )
              }
            >
              Download CSV data
            </button>
          </div>
        </SectionCard>
        <SectionCard
          title="Inventory Health"
          subtitle="Stock status across the current product catalog."
          action={<StatusBadge>26 Active Products</StatusBadge>}
        >
          <div
            className="health-distribution"
            aria-label="18 healthy, 5 low stock, 2 critical, 1 excess"
          >
            {inventoryHealth.map((row) => (
              <Link
                key={row.label}
                to={`/products?status=${encodeURIComponent(row.status)}`}
                aria-label={`View ${row.count} ${row.status.toLowerCase()} products`}
                style={{ width: `${row.percentage}%`, background: row.color }}
              />
            ))}
          </div>
          <div className="health-list">
            {inventoryHealth.map((row) => (
              <Link
                key={row.label}
                to={`/products?status=${encodeURIComponent(row.status)}`}
                className={`health-row health-${row.tone}`}
              >
                <span>
                  <i style={{ background: row.color }} />
                  {row.label}
                </span>
                <span>
                  {row.count} {row.count === 1 ? "Product" : "Products"}
                  <strong>{row.percentage}%</strong>
                </span>
              </Link>
            ))}
          </div>
          <div className="health-secondary">
            <div>
              <span>Stock Turnover</span>
              <strong>4.8x</strong>
              <small className="text-green">Current snapshot</small>
            </div>
            <div>
              <span>Stockout Frequency</span>
              <strong>1.4%</strong>
              <small className="text-muted">Reporting period</small>
            </div>
          </div>
        </SectionCard>
      </div>
      <div className="overview-bottom-grid">
        <SectionCard
          title={
            <>
              Replenishment Priority Queue{" "}
              <span className="status-dot text-red" />
            </>
          }
          subtitle="Current stock and saved replenishment recommendations."
          action={<span className="text-red">Review required</span>}
          className="overview-priority"
        >
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th className="numeric">Stock</th>
                  <th className="numeric">Demand (7d)</th>
                  <th className="numeric">Recommended</th>
                  <th>Priority</th>
                </tr>
              </thead>
              <tbody>
                {overviewPriority.map((product) => (
                  <tr key={product.id}>
                    <td>
                      <Link to={`/products?product=${product.id}`}>
                        <ProductLabel product={product} compact />
                      </Link>
                    </td>
                    <td
                      className={`numeric ${product.status === "Critical" ? "text-red" : ""}`}
                    >
                      {product.stock}
                    </td>
                    <td className="numeric">{product.demand}</td>
                    <td className="numeric">
                      <strong>{product.recommendedOrder} units</strong>
                    </td>
                    <td>
                      <StatusBadge
                        tone={
                          product.status === "Critical"
                            ? "red"
                            : product.recommendedOrder > 0
                              ? "amber"
                              : "green"
                        }
                      >
                        {product.status === "Critical"
                          ? "High"
                          : product.recommendedOrder > 0
                            ? "Review"
                            : "Healthy"}
                      </StatusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="overview-queue-footer">
            <Link className="inline-link" to="/planning">
              View full replenishment queue
              <ArrowRight size={15} />
            </Link>
            <Link className="btn btn-secondary" to="/planning">
              Review Recommendations
            </Link>
          </div>
        </SectionCard>
        <div className="stack">
          <SectionCard
            title={
              <>
                Demand Forecast{" "}
                <StatusBadge tone="blue">Next 7 Days</StatusBadge>
              </>
            }
            subtitle="Store demand outlook for November 1–7."
            action={
              <Link to="/forecast" className="inline-link">
                View Forecast
                <ArrowRight size={14} />
              </Link>
            }
          >
            <ForecastSummaryChart data={overviewForecast} />
            <div className="info-strip overview-forecast-total">
              <span>
                Projected 7D Units: <strong>326</strong>
              </span>
              <StatusBadge tone="green">+5.4% vs. prior</StatusBadge>
            </div>
          </SectionCard>
          <SectionCard
            title="Top Revenue Contributors"
            subtitle="Current 30-day revenue contribution and stock availability."
            action={<span className="text-muted">Top 5 products</span>}
          >
            <ol className="top-products">
              {overviewTopProducts.map(({ product, revenue, share }, index) => (
                <li key={product.id}>
                  <span className="product-rank">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <Link to={`/products?product=${product.id}`}>
                    <ProductLabel product={product} compact />
                  </Link>
                  <span className="contribution-revenue">
                    <strong>{money(revenue)}</strong>
                    <small>{share} share</small>
                  </span>
                  <InventoryBadge status={product.status} />
                </li>
              ))}
            </ol>
          </SectionCard>
        </div>
      </div>
    </div>
  );
}
