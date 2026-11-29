import { ArrowRight, Banknote, PackageX, ShoppingCart, SlidersHorizontal, Wallet } from "lucide-react";
import { Link, useOutletContext } from "react-router-dom";
import type { Overview } from "../api/types";
import { WeeklySalesChart } from "../components/charts/WeeklySalesChart";
import { EmptyState, KpiCard, LoadState, PageHeader, SectionCard } from "../components/common/Ui";
import { useResource, type Resource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { decimal, historicalDate, number, ratio } from "../utils/format";

export function OverviewPage() {
  const overview = useOutletContext<Resource<Overview>>();
  const weekly = useResource("weekly-sales", workspace.weeklySales);
  const view = overview.state.status === "ready" ? overview.state.data : null;
  const weeks = weekly.state.status === "ready" ? weekly.state.data : null;

  return (
    <>
      <PageHeader
        title="Overview"
        description="Historical sales and recorded inventory observations for the retail point."
      />
      <LoadState resource={overview} loading="Loading retail overview…" />
      {view && (
        view.visit_count === 0 ? <EmptyState>No retail observations are available.</EmptyState> : (
          <div className="kpi-grid overview-kpis">
            <KpiCard label="Total Units Sold" value={number(view.sales.units_sold)}
              icon={<ShoppingCart />} detail="Across the historical reporting period" />
            <KpiCard label="Revenue" value={decimal(view.sales.revenue)}
              icon={<Banknote />} detail="Source currency unspecified" />
            <KpiCard label="Gross Profit" value={decimal(view.sales.gross_profit)}
              icon={<Wallet />} detail="Source currency unspecified" />
            <KpiCard label="Empty on Arrival" value={ratio(view.empty_on_arrival_rate)}
              icon={<PackageX />} tone="red"
              detail={number(view.sales.empty_on_arrival_count) + " of " + number(view.sales.slot_observations) + " slot observations"} />
          </div>
        )
      )}
      <div className="dashboard-columns">
        <div className="stack">
          <SectionCard title="Weekly Sales Trend" subtitle="Recorded units sold by reporting week"
            action={<span className="chart-key"><i /> Units Sold</span>}>
            <LoadState resource={weekly} loading="Loading weekly sales…" />
            {weeks && (weeks.length
              ? <WeeklySalesChart weekly={weeks} label="Weekly recorded units sold across the historical reporting period" />
              : <EmptyState>No weekly sales observations are available.</EmptyState>)}
          </SectionCard>
          {weeks && weeks.length > 0 && (
            <SectionCard title="Recent Reporting Weeks" subtitle="Last four observed reporting weeks">
              <div className="table-scroll">
                <table className="data-table">
                  <thead><tr><th>Week starting</th><th className="numeric">Units Sold</th>
                    <th className="numeric">Revenue</th></tr></thead>
                  <tbody>
                    {weeks.slice(-4).map((week) => (
                      <tr key={week.week_start}>
                        <td>{historicalDate(week.week_start)}</td>
                        <td className="numeric">{number(week.units_sold)}</td>
                        <td className="numeric">{decimal(week.revenue)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </SectionCard>
          )}
        </div>
        <div className="stack">
          {view && view.visit_count > 0 && (
            <SectionCard title="Recorded Assortment" subtitle={historicalDate(view.last_visit_at) + " · Final observed visit"}>
              {view.historical_product_count > 0 && (
                <div className="availability-track" aria-hidden="true">
                  <span className="availability-color-0" style={{ width: ratio(view.latest_visit_product_count / view.historical_product_count) }} />
                  <span className="availability-color-1" style={{ flex: 1 }} />
                </div>
              )}
              <ul className="availability-list">
                <li><i className="availability-color-0" aria-hidden="true" />
                  <strong>Products at final visit</strong><b>{number(view.latest_visit_product_count)}</b></li>
                <li><i className="availability-color-1" aria-hidden="true" />
                  <strong>Earlier visits only</strong><b>{number(view.historical_product_count - view.latest_visit_product_count)}</b></li>
              </ul>
              <p className="text-muted">{number(view.historical_product_count)} historical products across {number(view.visit_count)} visits</p>
              <p className="text-muted">{historicalDate(view.first_visit_at)} – {historicalDate(view.last_visit_at)}</p>
            </SectionCard>
          )}
          <SectionCard className="planning-insight" title={<><SlidersHorizontal size={17} /> Planning</>}>
            <p>Review saved forecasts and assortment comparisons.</p>
            <Link className="btn btn-primary" to="/planning">Open Planning <ArrowRight size={14} /></Link>
          </SectionCard>
        </div>
      </div>
    </>
  );
}
