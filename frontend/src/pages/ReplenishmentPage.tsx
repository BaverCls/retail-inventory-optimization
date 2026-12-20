import { Link, useSearchParams } from "react-router-dom";
import type { Performance, SavedPlan, Schedule } from "../api/finalPlanning";
import { Bar, LoadState } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import { RECOMMENDED_VISITS, weekdayNames } from "../utils/planPresentation";

/** The visit frequency is shared by the assortment and replenishment tabs. */
export function usePlan() {
  const [params, setParams] = useSearchParams();
  const resource = useResource("ie2-plan", workspace.ie2Plan);
  const plan = resource.state.status === "ready" ? resource.state.data.plan : null;
  const find = (visits: number) => plan?.schedules.find((item) => item.visits_per_week === visits);
  const schedule = find(Number(params.get("visits"))) ?? find(RECOMMENDED_VISITS) ?? plan?.schedules[0];
  function setVisits(visits: number) {
    const next = new URLSearchParams(params);
    next.set("visits", String(visits));
    setParams(next, { replace: true });
  }
  return { resource, plan, schedule, setVisits };
}

export function PlanSource({ plan }: { plan: SavedPlan["plan"] }) {
  const { t } = useLocale();
  return (
    <p className="small" style={{ marginTop: 28 }}>
      {t("scModelGenerated")}. {t("ie2Assumptions")} {t("ie2ForecastSource")}: <code>{plan.forecast_run_id}</code>.
    </p>
  );
}

export function ReplenishmentTab() {
  const { t, language, metric, number } = useLocale();
  const { resource, plan, schedule, setVisits } = usePlan();
  if (!plan || !schedule) {
    return <section><h2>{t("replenishmentQuestion")}</h2>
      <LoadState resource={resource} loading={t("loadingWorkspace")} missing={t("ie2NotPublished")} /></section>;
  }
  const limit = Math.max(1, ...schedule.products.map((item) => item.target_stock));
  const products = [...schedule.products]
    .sort((a, b) => b.target_stock - a.target_stock || b.reorder_point - a.reorder_point);
  return (
    <>
      <section>
        <h2>{t("replenishmentQuestion")}</h2>
        <p className="lead"><PlanFinding plan={plan} /></p>
        <ScheduleTable plan={plan} schedule={schedule} onSelect={setVisits} />
      </section>
      <section className="section">
        <h2>{t("rulesFor", { visits: schedule.visits_per_week })}</h2>
        <p className="lead">
          {t("visitDays", { days: weekdayNames(schedule.weekdays, language) })}{" "}
          {t("ie2Interval", { interval: metric(schedule.review_days) })} {t("ruleText")}
        </p>
        <div className="table-scroll">
          <table className="min-800">
            <thead><tr>
              <th style={{ width: "26%" }}>{t("product")}</th><th>ABC</th><th className="num">{t("ie2ObservedSlots")}</th>
              <th className="num">{t("plannedSlots")}</th><th className="num">{t("reorderPoint")}</th>
              <th className="num">{t("targetStock")}</th><th style={{ width: "30%" }}>{t("ruleBars")}</th>
            </tr></thead>
            <tbody>{products.map((item) => (
              <tr key={item.product_id}>
                <th scope="row"><Link to={"/products?product=" + item.product_id}>{item.name}</Link></th>
                <td>{item.abc}</td>
                <td className="num">{number(item.observed_slots)}</td>
                <td className="num">{number(item.dp_slots)}</td>
                <td className="num">{number(item.reorder_point)}</td>
                <td className="num">{number(item.target_stock)}</td>
                <td><div className="rule-bar">
                  <i style={{ width: 100 * Math.max(0, item.target_stock) / limit + "%" }} />
                  <i style={{ width: 100 * Math.max(0, item.reorder_point) / limit + "%" }} />
                </div></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
        <PlanSource plan={plan} />
      </section>
    </>
  );
}

function PlanFinding({ plan }: { plan: SavedPlan["plan"] }) {
  const { t, rounded, number } = useLocale();
  const recommended = plan.schedules.find((item) => item.visits_per_week === RECOMMENDED_VISITS);
  if (!recommended) return null;
  const best = plan.schedules.reduce((a, b) => b.performance.net_contribution > a.performance.net_contribution ? b : a);
  return <>
    {t("planFinding", {
      visits: RECOMMENDED_VISITS, net: rounded(recommended.performance.net_contribution), baseNet: rounded(plan.baseline.net_contribution),
      refills: number(recommended.performance.refills), baseRefills: number(plan.baseline.refills),
    })}
    {best !== recommended && " " + t("planAlternative", {
      visits: best.visits_per_week, net: rounded(best.performance.net_contribution), lost: rounded(best.performance.lost_sales),
    })}
  </>;
}

function ScheduleTable({ plan, schedule, onSelect }: {
  plan: SavedPlan["plan"];
  schedule: Schedule;
  onSelect: (visits: number) => void;
}) {
  const { t, language, metric, number, ratio, rounded, share } = useLocale();
  const all = [...plan.schedules.map((item) => item.performance), plan.baseline];
  const max = (pick: (item: Performance) => number) => Math.max(...all.map(pick)) || 1;
  const limits = {
    lost: max((item) => item.lost_sales), net: max((item) => item.net_contribution), refills: max((item) => item.refills),
  };
  function cells(item: Performance, active: boolean) {
    const color = active ? "var(--teal)" : "var(--teal-pale)";
    return <>
      <td><Bar share={item.fill_rate} color={color} value={<span title={ratio(item.fill_rate)}>{share(item.fill_rate)}</span>} /></td>
      <td><Bar share={item.lost_sales / limits.lost} color={active ? "var(--orange)" : "var(--orange-pale)"}
        value={<span title={metric(item.lost_sales)}>{rounded(item.lost_sales, 1)}</span>} /></td>
      <td><Bar share={item.net_contribution / limits.net} color={color}
        value={<span title={metric(item.net_contribution)}>{rounded(item.net_contribution)}</span>} /></td>
      <td><Bar share={item.refills / limits.refills} color={color} value={number(item.refills)} /></td>
    </>;
  }
  return (
    <div className="table-scroll">
      <table className="min-800">
        <thead><tr><th style={{ width: "26%" }}>{t("visitPlan")}</th><th>{t("scFillRate")}</th>
          <th>{t("scLostSales")}, {t("units")}</th><th>{t("scNetContribution")}</th><th>{t("scRefills")}</th></tr></thead>
        <tbody>
          {plan.schedules.map((item) => {
            const active = item === schedule;
            const choose = () => onSelect(item.visits_per_week);
            return (
              <tr key={item.visits_per_week} className={active ? "selectable selected" : "selectable"} onClick={choose}>
                <td><button type="button" className="row-button" aria-pressed={active}>
                  {t("visitsPerWeek", { visits: item.visits_per_week })}
                  {item.visits_per_week === RECOMMENDED_VISITS && ", " + t("recommended")}
                  <span className="sub">{weekdayNames(item.weekdays, language)}. {t("totalVisits", { count: number(item.performance.visits) })}</span>
                </button></td>
                {cells(item.performance, active)}
              </tr>
            );
          })}
          <tr>
            <th scope="row">{t("ie2Baseline")}<span className="sub">{t("totalVisits", { count: number(plan.baseline.visits) })}</span></th>
            {cells(plan.baseline, false)}
          </tr>
        </tbody>
      </table>
    </div>
  );
}
