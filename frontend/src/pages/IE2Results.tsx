import { useState } from "react";
import { LoadState, SectionCard, StatusBadge } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";

export function IE2Results({ replenishment = false }: { replenishment?: boolean }) {
  const { t, number, metric, ratio, language } = useLocale();
  const saved = useResource("ie2-plan", workspace.ie2Plan);
  const [frequency, setFrequency] = useState<number | null>(null);
  const plan = saved.state.status === "ready" ? saved.state.data.plan : null;
  const schedule = plan?.schedules.find((item) => item.visits_per_week === frequency) ?? plan?.schedules[0];
  if (!plan || !schedule) {
    return <SectionCard title={t(replenishment ? "replenishment" : "ie2Assortment")}>
      <LoadState resource={saved} loading={t("loadingWorkspace")} missing={t("ie2NotPublished")} />
    </SectionCard>;
  }
  const weekday = new Intl.DateTimeFormat(language, { weekday: "short", timeZone: "UTC" });
  const visits = schedule.weekdays.map((day) => weekday.format(new Date(Date.UTC(2024, 0, 1 + day)))).join(", ");
  const kpis = [schedule.performance, plan.baseline];
  return (
    <SectionCard title={t(replenishment ? "replenishment" : "ie2Assortment")}>
      <StatusBadge tone="amber">{t("scModelGenerated")}</StatusBadge>
      <p>{t("ie2Assumptions")}</p>
      <p className="text-muted">{t("ie2ForecastSource")} <code>{plan.forecast_run_id}</code></p>
      <label className="field">
        <span>{t("scPerWeek")}</span>
        <select value={schedule.visits_per_week} onChange={(event) => setFrequency(Number(event.target.value))}>
          {plan.schedules.map((item) => <option value={item.visits_per_week} key={item.visits_per_week}>{item.visits_per_week}</option>)}
        </select>
      </label>
      <p>{visits} · {t("ie2Interval", { interval: metric(schedule.review_days) })}</p>
      {replenishment ? (
        <div className="table-scroll"><table className="data-table">
          <thead><tr><th>{t("scScenario")}</th><th>{t("scVisits")}</th><th>{t("scRefills")}</th><th>{t("scFillRate")}</th><th>{t("scLostSales")}</th><th>{t("scNetContribution")}</th></tr></thead>
          <tbody>{kpis.map((item, index) => <tr key={index}>
            <th>{t(index === 0 ? "ie2Replay" : "ie2Baseline")}</th><td>{number(item.visits)}</td><td>{number(item.refills)}</td>
            <td>{ratio(item.fill_rate)}</td><td>{metric(item.lost_sales)}</td><td>{metric(item.net_contribution)}</td>
          </tr>)}</tbody>
        </table></div>
      ) : <p>{t("ie2GrossObjective")} · DP {metric(schedule.dp_objective)} · {t("greedy")} {metric(schedule.greedy_objective)} · {t("ie2Baseline")} {metric(schedule.observed_objective)}</p>}
      <div className="table-scroll"><table className="data-table">
        <thead><tr><th>{t("products")}</th><th>ABC</th><th>{t("ie2ObservedSlots")}</th><th>DP</th>
          {replenishment ? <><th scope="col" style={{ textTransform: "none" }}>s</th><th scope="col" style={{ textTransform: "none" }}>S</th></> : <th>{t("greedy")}</th>}
        </tr></thead>
        <tbody>{schedule.products.map((product) => <tr key={product.product_id}>
          <th>{product.name}</th><td>{product.abc}</td><td>{number(product.observed_slots)}</td><td>{number(product.dp_slots)}</td>
          {replenishment ? <><td>{number(product.reorder_point)}</td><td>{number(product.target_stock)}</td></> : <td>{number(product.greedy_slots)}</td>}
        </tr>)}</tbody>
      </table></div>
    </SectionCard>
  );
}
