import {
  ArrowRight,
  Banknote,
  ShoppingCart,
  SlidersHorizontal,
  Wallet,
  PackageX,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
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
  InventoryBadge,
  ProductLabel,
} from "../components/common/ProductLabel";
import { KpiCard, PageHeader, SectionCard } from "../components/common/Ui";
import { getOverview, salesRevenue } from "../data/workspace";
import { money, number } from "../utils/format";

const availabilityNotes = {
  Healthy: "Normal stock levels",
  "Low Stock": "Review replenishment",
  Empty: "Currently out of stock",
};

export function OverviewPage() {
  const view = getOverview();
  const emptyCount =
    view.availability.find(({ status }) => status === "Empty")?.count ?? 0;
  const capacityUsed = (100 * view.stock) / view.capacity;

  return (
    <>
      <PageHeader
        title="Overview"
        description="Sales performance and inventory availability for the retail point."
      />
      <div className="kpi-grid overview-kpis">
        <KpiCard
          label="Total Units Sold"
          value={number(view.unitsSold)}
          icon={<ShoppingCart />}
          detail={
            <span className="text-green">
              {view.unitsChange} vs previous period
            </span>
          }
        />
        <KpiCard
          label="Revenue"
          value={money(view.revenue)}
          icon={<Banknote />}
          detail={`Target ${money(view.revenueTarget)}`}
        />
        <KpiCard
          label="Gross Profit"
          value={money(Math.round(view.profit))}
          icon={<Wallet />}
          detail={`Margin ${((100 * view.profit) / view.revenue).toFixed(1)}%`}
        />
        <KpiCard
          label="Empty / Stock-out Rate"
          value={
            <span className="text-red">
              {((100 * emptyCount) / view.productCount).toFixed(1)}%
            </span>
          }
          icon={<PackageX />}
          tone="red"
          detail={`${emptyCount} of ${view.productCount} products currently empty`}
        />
      </div>
      <div className="dashboard-columns">
        <div className="stack">
          <SectionCard
            title="Weekly Sales Trend"
            subtitle="Units sold across the last four reporting weeks"
            action={
              <span className="chart-key">
                <i /> Units Sold
              </span>
            }
          >
            <ChartFrame
              height={232}
              label={`Weekly sales. ${view.weeklySales.map(({ label, units }) => `${label} ${units} units`).join(", ")}`}
            >
              <AreaChart
                data={view.weeklySales}
                margin={{ left: 0, right: 22, top: 8, bottom: 0 }}
              >
                <CartesianGrid vertical={false} stroke="#e9effb" />
                <XAxis
                  dataKey="label"
                  axisLine={false}
                  tickLine={false}
                  height={28}
                  tickMargin={8}
                />
                <YAxis
                  width={42}
                  axisLine={false}
                  tickLine={false}
                  allowDecimals={false}
                  domain={["auto", "auto"]}
                />
                <Tooltip contentStyle={chartTooltipStyle} />
                <Area
                  dataKey="units"
                  name="Units Sold"
                  stroke={chartColors.blue}
                  strokeWidth={2.5}
                  fill="#eaf1ff"
                  dot={{ r: 4, fill: "#fff", strokeWidth: 2 }}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ChartFrame>
          </SectionCard>
          <SectionCard
            title="Top Products"
            subtitle="Leading products by recorded sales volume"
            action={
              <span className="text-muted">
                Top {view.topProducts.length} of {view.productCount}
              </span>
            }
          >
            <div className="table-scroll">
              <table className="data-table top-products-table">
                <thead>
                  <tr>
                    <th>Product</th>
                    <th className="numeric">Units Sold</th>
                    <th className="numeric">Revenue</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {view.topProducts.map((product) => (
                    <tr key={product.id}>
                      <td>
                        <Link to={`/products?product=${product.id}`}>
                          <ProductLabel
                            product={product}
                            secondary={product.category}
                          />
                        </Link>
                      </td>
                      <td className="numeric">{number(product.unitsSold)}</td>
                      <td className="numeric">
                        {money(salesRevenue(product))}
                      </td>
                      <td>
                        <InventoryBadge status={product.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </SectionCard>
        </div>
        <div className="stack">
          <SectionCard
            title="Inventory & Availability"
            subtitle={`Shelf distribution across ${view.productCount} monitored products`}
          >
            <div className="availability-track" aria-hidden="true">
              {view.availability.map(({ status, count }, index) => (
                <span
                  key={status}
                  className={`availability-color-${index}`}
                  style={{ width: `${(100 * count) / view.productCount}%` }}
                />
              ))}
            </div>
            <ul className="availability-list">
              {view.availability.map(({ status, count }, index) => (
                <li key={status}>
                  <i
                    className={`availability-color-${index}`}
                    aria-hidden="true"
                  />
                  <div>
                    <strong>{status}</strong>
                    <small>{availabilityNotes[status]}</small>
                  </div>
                  <b>{count}</b>
                </li>
              ))}
            </ul>
            <div className="inset capacity-summary">
              <div>
                <span>Total Shelf Capacity</span>
                <strong>{capacityUsed.toFixed(1)}%</strong>
              </div>
              <progress
                aria-label="Shelf capacity used"
                value={view.stock}
                max={view.capacity}
              />
              <small>
                {view.stock} / {view.capacity} units placed
              </small>
            </div>
          </SectionCard>
          <SectionCard
            className="planning-insight"
            title={
              <>
                <SlidersHorizontal size={17} /> Planning Insight
              </>
            }
          >
            <p>
              {view.reorderCount} products have saved replenishment
              recommendations.
            </p>
            <Link className="btn btn-primary" to="/planning?tab=replenishment">
              Open Planning <ArrowRight size={14} />
            </Link>
          </SectionCard>
        </div>
      </div>
    </>
  );
}
