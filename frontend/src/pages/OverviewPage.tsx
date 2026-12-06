import { ArrowRight, Banknote, PackageX, ShoppingCart, SlidersHorizontal, Wallet } from "lucide-react";
import { Link, useOutletContext } from "react-router-dom";
import type { Overview } from "../api/types";
import { WeeklySalesChart } from "../components/charts/WeeklySalesChart";
import { EmptyState, KpiCard, LoadState, PageHeader, SectionCard } from "../components/common/Ui";
import { useResource, type Resource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";

export function OverviewPage() {
  const { t, decimal, historicalDate, number, ratio } = useLocale();
  const overview = useOutletContext<Resource<Overview>>();
  const weekly = useResource("weekly-sales", workspace.weeklySales);
  const view = overview.state.status === "ready" ? overview.state.data : null;
  const weeks = weekly.state.status === "ready" ? weekly.state.data : null;

  return (
    <>
      <PageHeader
        title={t("overview")}
        description={t("overviewDescription")}
      />
      <LoadState resource={overview} loading={t("loadingOverview")} />
      {view && (
        view.visit_count === 0 ? <EmptyState>{t("noRetail")}</EmptyState> : (
          <div className="kpi-grid overview-kpis">
            <KpiCard label={t("totalUnits")} value={number(view.sales.units_sold)}
              icon={<ShoppingCart />} detail={t("acrossPeriod")} />
            <KpiCard label={t("revenue")} value={decimal(view.sales.revenue)}
              icon={<Banknote />} detail={t("currency")} />
            <KpiCard label={t("grossProfit")} value={decimal(view.sales.gross_profit)}
              icon={<Wallet />} detail={t("currency")} />
            <KpiCard label={t("emptyArrival")} value={ratio(view.empty_on_arrival_rate)}
              icon={<PackageX />} tone="red"
              detail={t("emptyArrivalDetail", { empty: number(view.sales.empty_on_arrival_count), total: number(view.sales.slot_observations) })} />
          </div>
        )
      )}
      <div className="dashboard-columns">
        <div className="stack">
          <SectionCard title={t("weeklyTrend")} subtitle={t("weeklyTrendDetail")}
            action={<span className="chart-key"><i /> {t("unitsSold")}</span>}>
            <LoadState resource={weekly} loading={t("loadingWeekly")} />
            {weeks && (weeks.length
              ? <WeeklySalesChart weekly={weeks} label={t("weeklyChart")} />
              : <EmptyState>{t("noWeekly")}</EmptyState>)}
          </SectionCard>
          {weeks && weeks.length > 0 && (
            <SectionCard title={t("recentWeeks")} subtitle={t("fourWeeks")}>
              <div className="table-scroll">
                <table className="data-table">
                  <thead><tr><th>{t("weekStarting")}</th><th className="numeric">{t("unitsSold")}</th>
                    <th className="numeric">{t("revenue")}</th></tr></thead>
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
            <SectionCard title={t("recordedAssortment")} subtitle={t("finalVisitOn", { date: historicalDate(view.last_visit_at) })}>
              {view.historical_product_count > 0 && (
                <div className="availability-track" aria-hidden="true">
                  <span className="availability-color-0" style={{ width: (100 * view.latest_visit_product_count / view.historical_product_count) + "%" }} />
                  <span className="availability-color-1" style={{ flex: 1 }} />
                </div>
              )}
              <ul className="availability-list">
                <li><i className="availability-color-0" aria-hidden="true" />
                  <strong>{t("productsAtFinal")}</strong><b>{number(view.latest_visit_product_count)}</b></li>
                <li><i className="availability-color-1" aria-hidden="true" />
                  <strong>{t("earlierOnly")}</strong><b>{number(view.historical_product_count - view.latest_visit_product_count)}</b></li>
              </ul>
              <p className="text-muted">{t("visitCoverage", { products: number(view.historical_product_count), visits: number(view.visit_count) })}</p>
              <p className="text-muted">{historicalDate(view.first_visit_at)} – {historicalDate(view.last_visit_at)}</p>
            </SectionCard>
          )}
          <SectionCard className="planning-insight" title={<><SlidersHorizontal size={17} /> {t("planning")}</>}>
            <p>{t("openPlanningText")}</p>
            <Link className="btn btn-primary" to="/planning">{t("openPlanning")} <ArrowRight size={14} /></Link>
          </SectionCard>
        </div>
      </div>
    </>
  );
}
