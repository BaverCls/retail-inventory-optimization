import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import type { PlanProduct } from "../api/finalPlanning";
import type { OptimizationDetail } from "../api/types";
import { Bar, EmptyState, Figures, LoadState, Segments, Select } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import { knownLabel, type MessageKey, type Translate } from "../i18n/messages";
import { RECOMMENDED_VISITS, weekdayNames } from "../utils/planPresentation";
import { shortName } from "../utils/retailPresentation";
import { PlanSource, usePlan } from "./ReplenishmentPage";

export function AssortmentTab() {
  const { t } = useLocale();
  const [params, setParams] = useSearchParams();
  const [view, setView] = useState<"plan" | "earlier">(params.has("run") ? "earlier" : "plan");
  const { resource, plan, schedule, setVisits } = usePlan();
  const planned = view === "plan";
  return (
    <>
      <div className="toolbar">
        <Segments label={t("resultSet")} value={view} options={[["plan", t("ie2Plan")], ["earlier", t("ie2Legacy")]]}
          onChange={(next) => {
            setView(next);
            if (next === "plan" && params.has("run")) {
              const rest = new URLSearchParams(params);
              rest.delete("run");
              setParams(rest, { replace: true });
            }
          }} />
        {planned && plan && schedule && (
          <Segments label={t("scPerWeek")} caption={t("scPerWeek")} value={schedule.visits_per_week} onChange={setVisits}
            options={plan.schedules.map(({ visits_per_week: visits }) =>
              [visits, visits + (visits === RECOMMENDED_VISITS ? ", " + t("recommended") : "")] as const)} />
        )}
      </div>
      <div style={{ paddingTop: 28 }}>
        {!planned ? <EarlierTrial /> : plan && schedule ? <PlanView plan={plan} schedule={schedule} /> : (
          <section><h2>{t("ie2Assortment")}</h2>
            <LoadState resource={resource} loading={t("loadingWorkspace")} missing={t("ie2NotPublished")} /></section>
        )}
      </div>
    </>
  );
}

function PlanView({ plan, schedule }: {
  plan: NonNullable<ReturnType<typeof usePlan>["plan"]>;
  schedule: NonNullable<ReturnType<typeof usePlan>["schedule"]>;
}) {
  const { t, language, metric, number, rounded, share } = useLocale();
  const [all, setAll] = useState(0);
  const changed = schedule.products.filter((item) => item.observed_slots !== item.dp_slots);
  const names = (items: PlanProduct[]) => items.map((item) => shortName(item.name)).join(", ") || t("none");
  const rows = [...(all ? schedule.products : changed)]
    .sort((a, b) => b.dp_slots - a.dp_slots || b.observed_slots - a.observed_slots);
  const slots = schedule.products.reduce((sum, item) => sum + item.dp_slots, 0);
  const objectives = [
    [t("slotsInMachine"), schedule.observed_objective, "var(--grey-bar)"],
    [t("greedy"), schedule.greedy_objective, "var(--teal-pale)"],
    [t("dynamic_programming"), schedule.dp_objective, "var(--teal)"],
  ] as const;
  const limit = Math.max(...objectives.map(([, value]) => value)) || 1;
  const gain = schedule.dp_objective - schedule.observed_objective;
  const gap = schedule.dp_objective - schedule.greedy_objective;
  return (
    <section>
      <h2>{t("assortmentQuestion", { count: number(slots) })}</h2>
      <p className="lead">{t("assortmentFinding", {
        gained: names(changed.filter((item) => item.dp_slots > item.observed_slots)),
        lost: names(changed.filter((item) => item.dp_slots < item.observed_slots)),
        same: number(schedule.products.length - changed.length),
      })}</p>
      <div className="columns">
        <div className="wide">
          <div className="toolbar">
            <h3 style={{ margin: 0 }}>{t("slotAllocation")}</h3>
            <Segments label={t("list")} value={all} onChange={setAll}
              options={[[0, t("changedProducts")], [1, t("allProducts")]]} />
          </div>
          {rows.length ? (
            <div className="table-scroll">
              <table className="min-600">
                <thead><tr><th style={{ width: "36%" }}>{t("product")}</th><th>ABC</th><th>{t("slotsInMachine")}</th>
                  <th>{t("plannedDp")}</th><th className="num">{t("greedy")}</th></tr></thead>
                <tbody>{rows.map((item) => (
                  <tr key={item.product_id}>
                    <th scope="row"><Link to={"/products?product=" + item.product_id}>{item.name}</Link></th>
                    <td>{item.abc}</td>
                    <td><div className="cells"><b>{number(item.observed_slots)}</b>
                      {Array.from({ length: item.observed_slots }, (_, i) => <i key={i} className="cell-old" />)}</div></td>
                    <td><div className="cells"><b>{number(item.dp_slots)}</b>
                      {Array.from({ length: Math.max(item.dp_slots, item.observed_slots) }, (_, i) => (
                        <i key={i} className={i >= item.dp_slots ? "cell-gone" : i >= item.observed_slots ? "cell-new" : "cell-kept"} />
                      ))}</div></td>
                    <td className="num">{number(item.greedy_slots)}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          ) : <EmptyState>{t("noSlotChanges")}</EmptyState>}
          <div className="legend" style={{ marginTop: 12 }}>
            <span><i className="cell cell-kept" />{t("slotKept")}</span>
            <span><i className="cell cell-new" />{t("slotAdded")}</span>
            <span><i className="cell cell-gone" />{t("slotGivenUp")}</span>
          </div>
        </div>
        <div>
          <h3>{t("ie2GrossObjective")}</h3>
          <div style={{ display: "grid", gap: 12 }}>{objectives.map(([label, value, color]) => (
            <div key={label}>{label}
              <Bar after share={value / limit} color={color} value={<b title={metric(value)}>{rounded(value, 1)}</b>} /></div>
          ))}</div>
          <p style={{ marginTop: 18 }}>
            {t("objectiveGain", { gain: rounded(gain, 1), share: share(schedule.observed_objective ? gain / schedule.observed_objective : null) })}{" "}
            {Math.abs(gap) < 0.005 ? t("greedySame") : t("greedyGap", { gap: rounded(gap, 2) })}
          </p>
          <p className="small">{t("objectiveNote")}{" "}
            <Link to={"/planning?tab=replenishment&visits=" + schedule.visits_per_week}>{t("openReplenishment")}</Link></p>
          <p className="small">{t("visitDays", { days: weekdayNames(schedule.weekdays, language) })}{" "}
            {t("ie2Interval", { interval: metric(schedule.review_days) })}</p>
        </div>
      </div>
      <PlanSource plan={plan} />
    </section>
  );
}

// Only the application-owned demo phrases have translations. Explicit-run
// descriptions and other authored provenance remain in their source language.
const demoDescriptions = new Map<string, MessageKey>([
  ["Products assigned a slot at the final recorded visit with a complete preferred-model future series", "demoPolicy"],
  ["Sum of the saved preferred model's weekly sales estimates across the run horizon", "demoContribution"],
  ["Count of the product's assigned slots at the final recorded visit, used as a planning proxy", "demoWeight"],
  ["Manifest budget in recorded slot positions for the provisional comparison", "demoBudget"],
]);

function measureRuntime(ns: number, format: (value: number) => string) {
  if (ns >= 1_000_000) return format(ns / 1_000_000) + " ms";
  if (ns >= 1_000) return format(ns / 1_000) + " µs";
  return format(ns) + " ns";
}

function warningText(t: Translate, message: string, excludedCount: number, format: (value: number) => string) {
  if (message === "Provisional inputs are for demonstration and require IE-2 review.") {
    return t("warnProvisional");
  }
  if (message === excludedCount + " products at the final visit have unavailable forecast inputs.") {
    return t("warnExcluded", { count: format(excludedCount) });
  }
  if (message === "Candidates with zero or negative contributions are excluded from selection.") {
    return t("warnNonpositive");
  }
  return message;
}

function EarlierTrial() {
  const { t, historicalDate, number } = useLocale();
  const [params, setParams] = useSearchParams();
  const list = useResource("optimization-runs", workspace.optimizationRuns);
  const page = list.state.status === "ready" ? list.state.data : null;
  const runId = page ? params.get("run") ?? page.items[0]?.run_id ?? null : null;
  const detail = useResource(runId && "optimization-run:" + runId, (signal) => workspace.optimizationRun(runId!, signal));

  return (
    <section>
      <h2>{t("earlierQuestion")}</h2>
      <p className="lead">{t("legacyAssortmentNotice")}</p>
      <LoadState resource={list} loading={t("loadingAssortments")} />
      {page && !runId && <EmptyState>{t("noAssortmentRuns")}</EmptyState>}
      {page && runId && (
        <div className="inline">
          <Select label={t("savedOptimizationRun")} value={runId} onChange={(value) => {
            const next = new URLSearchParams(params);
            next.set("run", value);
            setParams(next);
          }}>
            {!page.items.some((item) => item.run_id === runId) && <option value={runId}>{runId}</option>}
            {page.items.map((item) => (
              <option key={item.run_id} value={item.run_id}>
                {historicalDate(item.created_at)}, {item.run_id.slice(0, 8)}, {t(item.approval_status)}
              </option>
            ))}
          </Select>
          {detail.state.status === "ready" && (
            <b>{t(detail.state.data.approval_status === "provisional" ? "pendingApproval" : "approved")}</b>
          )}
          {page.total > page.items.length && <span className="muted">{t("latestRuns", { count: number(page.items.length) })}</span>}
        </div>
      )}
      <LoadState resource={detail} loading={t("loadingAssortmentResult")} missing={t("assortmentGone")} />
      {detail.state.status === "ready" && <TrialResult data={detail.state.data} />}
    </section>
  );
}

function TrialResult({ data }: { data: OptimizationDetail }) {
  const { t, decimal, historicalDate, number, ratio, metric } = useLocale();
  const catalog = useResource("product-performance", workspace.productPerformance);
  const names = new Map(catalog.state.status === "ready"
    ? catalog.state.data.items.map((item) => [item.product_id, item.name]) : []);
  const capacityUnit = data.capacity_unit === "recorded_slot_positions" ? t("recorded_slot_positions") : data.capacity_unit;
  const contributionUnit = data.contribution_unit === "forecast_sales_units" ? t("forecast_sales_units") : data.contribution_unit;
  const exact = data.results.find(({ algorithm }) => algorithm === "dynamic_programming");
  const greedy = data.results.find(({ algorithm }) => algorithm === "greedy");
  const exactIds = new Set(exact?.selected_product_ids);
  const greedyIds = new Set(greedy?.selected_product_ids);
  const same = exact && greedy && exactIds.size === greedyIds.size && [...exactIds].every((id) => greedyIds.has(id));
  const sources = [
    ["contribution", data.provenance.contribution],
    ["requirements", data.provenance.capacity_requirement],
    ["totalBudget", data.provenance.total_capacity],
  ] as const;

  function describe(text: string) {
    const key = data.mode === "forecast_demo" ? demoDescriptions.get(text) : undefined;
    return key ? t(key) : text;
  }
  const selection = (result: unknown, chosen: boolean) =>
    !result ? t("unavailable") : chosen ? <b>{t("yes")}</b> : <span className="muted">{t("no")}</span>;

  return (
    <>
      {exact && greedy && <p className="lead" style={{ marginTop: 20 }}>{t(same ? "sameSelection" : "differentSelection", { count: number(exact.selected_count) })}</p>}
      <Figures items={[
        {
          label: t("selectedProducts"), value: exact ? number(exact.selected_count) : t("unavailable"),
          detail: t("candidateSummary", { count: number(data.candidate_count), algorithm: t("dynamic_programming") }),
        },
        {
          label: t("capacityUsed"), value: exact ? number(exact.capacity_used) : t("unavailable"),
          detail: t("budgetOf", { count: number(data.total_capacity), unit: capacityUnit }),
        },
        {
          label: t("objectiveValue"), value: exact ? metric(Number(exact.objective_value)) : t("unavailable"),
          exact: exact && decimal(exact.objective_value), detail: contributionUnit + ", " + t("dynamic_programming"),
        },
      ]} />
      <h3 style={{ marginTop: 32 }}>{t("compareAlgorithms")}</h3>
      {data.results.length ? (
        <div className="table-scroll">
          <table className="min-800">
            <thead><tr><th>{t("algorithm")}</th><th className="num">{t("objective")}, {contributionUnit}</th>
              <th className="num">{t("selected")}</th><th className="num">{t("capacityUsed")}</th>
              <th className="num">{t("utilization")}</th><th className="num">{t("runtime")}</th></tr></thead>
            <tbody>{data.results.map((row) => (
              <tr key={row.algorithm}>
                <th scope="row">{t(row.algorithm)}</th>
                <td className="num">{decimal(row.objective_value)}</td>
                <td className="num">{number(row.selected_count)}</td>
                <td className="num">{number(row.capacity_used)} / {number(data.total_capacity)}</td>
                <td className="num">{ratio(row.capacity_utilization)}</td>
                <td className="num">{measureRuntime(row.runtime_ns, metric)}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      ) : <EmptyState>{t("noAlgorithmResults")}</EmptyState>}
      <p className="small">{t("objectiveGapText", {
        gap: decimal(data.objective_difference), unit: contributionUnit, relative: ratio(data.relative_objective_gap),
      })}</p>
      {data.warnings.length > 0 && (
        <ul className="warning">{data.warnings.map((warning) => (
          <li key={warning}>{warningText(t, warning, data.excluded_count, number)}</li>
        ))}</ul>
      )}
      <h3 style={{ marginTop: 32 }}>{t("candidates", { count: number(data.candidate_count) })}</h3>
      {data.candidates.length ? (
        <div className="table-scroll tall" tabIndex={0} role="group" aria-label={t("assortmentResults")}>
          <table className="min-600">
            <thead><tr><th>{t("product")}</th><th className="num">{t("contribution")}</th><th className="num">{t("requiredCapacity")}</th>
              <th>{t("greedySelected")}</th><th>{t("dpSelected")}</th></tr></thead>
            <tbody>{data.candidates.map((item) => (
              <tr key={item.product_id}>
                <th scope="row"><Link to={"/products?product=" + item.product_id}>
                  {item.product_name || t("productWithId", { id: item.product_id })}</Link></th>
                <td className="num">{decimal(item.contribution)}</td>
                <td className="num">{number(item.capacity_requirement)}</td>
                <td>{selection(greedy, greedyIds.has(item.product_id))}</td>
                <td>{selection(exact, exactIds.has(item.product_id))}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      ) : <EmptyState>{t("noCandidates")}</EmptyState>}
      {data.exclusions.length > 0 && (
        <>
          <h3 style={{ marginTop: 32 }}>{t("excludedCandidates")}</h3>
          <p className="muted">{t("exclusionSubtitle")}</p>
          <div className="table-scroll">
            <table>
              <thead><tr><th>{t("product")}</th><th>{t("reason")}</th></tr></thead>
              <tbody>{data.exclusions.map(({ product_id: id, reason, detail }) => (
                <tr key={id}>
                  <th scope="row"><Link to={"/products?product=" + id}>{names.get(id) || t("productWithId", { id })}</Link>
                    <span className="sub">{t("identifier", { id })}</span></th>
                  <td>{knownLabel(t, reason)}{detail && ", " + knownLabel(t, detail)}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </>
      )}
      <details style={{ marginTop: 20 }}>
        <summary>{t("optimizationInputs")}</summary>
        <p>{describe(data.provenance.candidate_policy)}</p>
        <dl className="facts">
          {sources.map(([name, source]) => (
            <div key={name}><dt>{t(name)} ({t(source.kind)})</dt><dd>{describe(source.description)}</dd></div>
          ))}
          <div><dt>{t("runId")}</dt><dd>{data.run_id}</dd></div>
          {data.approval_reference && <div><dt>{t("approvalReference")}</dt><dd>{data.approval_reference}</dd></div>}
          {data.source_forecast_run && (
            <div>
              <dt>{t("sourceForecast", { count: number(data.source_forecast_run.horizon_weeks), date: historicalDate(data.source_forecast_run.anchor_week) })}</dt>
              <dd>{data.source_forecast_run.run_id}</dd>
            </div>
          )}
          {data.source_visited_at && <div><dt>{t("sourceVisit")}</dt><dd>{historicalDate(data.source_visited_at)}</dd></div>}
        </dl>
      </details>
    </>
  );
}
