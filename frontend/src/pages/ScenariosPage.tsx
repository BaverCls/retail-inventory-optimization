import { Fragment } from "react";
import { Link, useSearchParams } from "react-router-dom";
import type { ScenarioDetail, ScenarioSet, ScenarioSummary } from "../api/types";
import { Bar, EmptyState, Figures, LoadState, Segments } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import type { MessageKey, Translate } from "../i18n/messages";
import {
  baseGroup, baseScenarioId, chartKpis, kpiChartRows, kpiFormatter, scenarioGroups, scenariosInGroup,
  scenarioVariant, walkAwayRange, type ChartKpi, type Variant,
} from "../utils/scenarioPresentation";

const DEFAULT_SCENARIO = "A_visits_5";
const kpiLabels: Record<ChartKpi, MessageKey> = {
  fill_rate: "scFillRate",
  lost_sales: "scLostSales",
  net_contribution: "scNetContribution",
  product_refills: "scRefills",
};

// The engine writes these phrases in English. Unknown text is shown as recorded.
const phrases = new Map<string, MessageKey>([
  ["A. Visit schedule", "scGroupVisits"], ["B. IE-2 slot allocation", "scGroupAllocation"],
  ["C. Demand level", "scGroupDemand"], ["D. Demand drop", "scGroupDrop"], ["E. Replenishment rule", "scGroupRule"],
  ["1/wk Mon", "scDays1"], ["2/wk Mon-Thu", "scDays2"], ["3/wk Mon-Wed-Fri", "scDays3"],
  ["5/wk Mon-Fri", "scDays5"], ["6/wk Mon-Sat (Friday-night visit)", "scDays6"],
  ["current (Aug 2008)", "scAllocCurrent"], ["IE-2 DP (1/wk)", "scAlloc1"], ["IE-2 DP (2/wk)", "scAlloc2"],
  ["IE-2 DP (3/wk)", "scAlloc3"], ["IE-2 DP (5/wk)", "scAlloc5"],
  ["IE-2 DP, physical capacity (3/wk)", "scAllocPhysical"],
  ["(s, S), paired thresholds and targets from IE-2", "scRuleSs"], ["fill to par", "scRulePar"],
  ["visit cost 10 per visit (assumed, same value as IE-2 Report No. 4)", "scA1"],
  ["groups A-D use recorded August 2008 capacity; both Group E policies use the IE-2 physical shelf", "scA2"],
  ["no seasonality and no holidays; demand drop modelled as a constant multiplier per scenario", "scA3"],
  ["a delisted product keeps its customers; they substitute or walk away", "scA4"],
  ["IE-2 slot allocations and reorder points are historical proposals, pending shared contract approval", "scA5"],
  ["curated workbook Otomat_9561_Veri_Seti.xlsx (Conlon & Mortimer 2021 data), calibration window 2008-01-01 to 2008-08-31", "scSourceText"],
  ["Negative Binomial per product, censored MLE (Report No. 3)", "scDistribution"],
  ["derived (Report No. 4)", "scPKind"], ["Monday, machine full", "scStart"],
  ["scenario_catalog.csv describes each scenario; scenario_kpis.csv has one row per scenario and KPI (mean and 95% confidence interval over replications); scenario_products.csv has per-product means. Compare scenarios only within the same horizon. Report lost sales together with the *_p_low / *_p_high variants.", "scHowToReadText"],
]);

function phrase(t: Translate, text: string) {
  const key = phrases.get(text);
  return key ? t(key) : text;
}

export function ScenariosPage() {
  const { t } = useLocale();
  const list = useResource("scenarios", workspace.scenarios);
  if (list.state.status !== "ready" || !list.state.data.scenarios.length) {
    return <section><h2>{t("scSavedResults")}</h2>
      {/* A 503 here means the saved files are missing, not that the database is down. */}
      <LoadState resource={list} loading={t("scLoading")} missing={t("scGone")} unavailable={t("scUnavailable")} />
      {list.state.status === "ready" && <EmptyState>{t("scNone")}</EmptyState>}
    </section>;
  }
  return <ScenarioWorkspace data={list.state.data} />;
}

function ScenarioWorkspace({ data }: { data: ScenarioSet }) {
  const { t, language, number, rounded } = useLocale();
  const [params, setParams] = useSearchParams();
  const groups = [...new Set(scenarioGroups(data.scenarios).map(baseGroup))];
  const requestedGroup = params.get("group");
  const group = requestedGroup === "all" ? "all"
    : requestedGroup && groups.includes(baseGroup(requestedGroup)) ? baseGroup(requestedGroup) : groups[0];
  const inGroup = group === "all" ? data.scenarios : data.scenarios.filter((item) => baseGroup(item.group) === group);
  const requested = data.scenarios.find((item) => item.scenario_id === params.get("scenario"));
  const requestedVariant = params.get("p");
  const wanted: Variant = requestedVariant === "low" || requestedVariant === "high" ? requestedVariant
    : requestedVariant === "base" || !requested ? "base" : scenarioVariant(requested.scenario_id);
  const variants = (["low", "base", "high"] as const)
    .filter((variant) => inGroup.some((item) => scenarioVariant(item.scenario_id) === variant));
  const variant = variants.includes(wanted) ? wanted : variants[0];
  const rows = scenariosInGroup(inGroup, null).filter((item) => scenarioVariant(item.scenario_id) === variant);
  const baseId = baseScenarioId(requested?.scenario_id ?? DEFAULT_SCENARIO);
  const selected = rows.find((item) => baseScenarioId(item.scenario_id) === baseId) ?? rows[0];
  const detail = useResource("scenario:" + selected.scenario_id, (signal) => workspace.scenario(selected.scenario_id, signal));
  const [pLow, pHigh] = data.walk_away_prob.supported_range;
  const p = { low: pLow, base: data.walk_away_prob.value, high: pHigh };

  function update(changes: Record<string, string>) {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(changes)) next.set(key, value);
    setParams(next, { replace: true });
  }

  return (
    <>
      <div className="toolbar">
        <Segments label={t("scGroup")} value={group} onChange={(value) => update({ group: value, p: variant })}
          options={[...groups.map((name) => [name, phrase(t, name)] as const), ["all", t("scAllGroups")]]} />
        {variants.length > 1 && (
          <Segments label={t("scWalkAwayShort")} caption={t("scWalkAwayShort")} value={variant}
            onChange={(value) => update({ p: value, scenario: baseScenarioId(selected.scenario_id) })}
            options={variants.map((item) => [item, rounded(p[item], 2)] as const)} />
        )}
      </div>
      <section style={{ paddingTop: 28 }}>
        <h2>{t(group === "all" ? "scAllTitle" : groupQuestion(group))}</h2>
        <p className="lead"><Finding rows={rows} group={group} /></p>
        <ComparisonTable rows={rows} selected={selected} showGroup={group === "all"}
          onSelect={(id) => update({ scenario: id, p: variant })} />
        <p className="small">
          {t("scChartNote")} {t("scCompareSubtitle", { reps: number(data.replications), days: data.horizon_days })} {t("scReadOnly")}
        </p>
      </section>
      <section className="section">
        <h2>{scenarioLabel(t, selected, language)}</h2>
        <div style={{ margin: "16px 0 32px" }} aria-live="polite"><ScenarioFigures data={data} scenario={selected} /></div>
        <h3>{t("scProductsSubtitle")}</h3>
        <LoadState resource={detail} loading={t("scLoadingOne")} missing={t("scGone")} unavailable={t("scUnavailable")} />
        {detail.state.status === "ready" && <ProductTable detail={detail.state.data} />}
        <ScenarioInputs data={data} scenario={selected} />
      </section>
    </>
  );
}

function groupQuestion(group: string): MessageKey {
  const questions: Record<string, MessageKey> = {
    A: "scAskVisits", B: "scAskAllocation", C: "scAskDemand", D: "scAskDrop", E: "scAskRule",
  };
  return questions[group[0]] ?? "scCompare";
}

function scenarioLabel(t: Translate, item: ScenarioSummary, language: "en" | "tr") {
  const demand = t("scDemandTimes", {
    multiplier: item.demand_multiplier.toLocaleString(language, { minimumFractionDigits: 2 }),
  });
  const visits = t("visitsPerWeek", { visits: item.visits_per_week });
  switch (item.scenario_id[0]) {
    case "A": return visits;
    case "B": return visits + ", " + phrase(t, baseGroup(item.group)).replace(/^./, (first) => first.toLocaleLowerCase(language));
    case "C": return demand;
    case "D": return demand + ", " + visits;
    case "E": return phrase(t, item.replenishment_policy) + ", " + demand;
    default: return item.description;
  }
}

function Finding({ rows, group }: { rows: ScenarioSummary[]; group: string }) {
  const { t, language } = useLocale();
  const format = kpiFormatter(language);
  const value = (item: ScenarioSummary, kpi: ChartKpi) => format(item.kpis[kpi]?.mean, item.kpis[kpi]?.unit ?? "") ?? t("unavailable");
  if (group === "all") return <>{t("scAllText", { count: rows.length })}</>;
  if (group[0] === "C") {
    const ordered = [...rows].sort((a, b) => a.demand_multiplier - b.demand_multiplier);
    const low = ordered[0], high = ordered[ordered.length - 1];
    const times = (item: ScenarioSummary) => item.demand_multiplier.toLocaleString(language, { minimumFractionDigits: 2 });
    return <>{t("scDemandFinding", {
      low: times(low), lowLost: value(low, "lost_sales"), high: times(high), highLost: value(high, "lost_sales"),
    })}</>;
  }
  // Net contribution is only comparable between scenarios that face the same demand.
  const levels = [...new Set(rows.map((item) => item.demand_multiplier))];
  return <>{levels.map((level) => {
    const candidates = rows.filter((item) => item.demand_multiplier === level && item.kpis.net_contribution?.mean != null);
    if (!candidates.length) return null;
    const best = candidates.reduce((a, b) => b.kpis.net_contribution.mean! > a.kpis.net_contribution.mean! ? b : a);
    return (
      <Fragment key={level}>
        {t("scBest", {
          scenario: scenarioLabel(t, best, language), net: value(best, "net_contribution"), fill: value(best, "fill_rate"),
        })}{" "}
      </Fragment>
    );
  })}</>;
}

function ComparisonTable({ rows, selected, showGroup, onSelect }: {
  rows: ScenarioSummary[];
  selected: ScenarioSummary;
  showGroup: boolean;
  onSelect: (id: string) => void;
}) {
  const { t, language } = useLocale();
  const format = kpiFormatter(language);
  const bars = Object.fromEntries(chartKpis.map((kpi) => {
    const values = kpiChartRows(rows, kpi);
    const limit = rows[0].kpis[kpi]?.unit === "share" ? 1 : Math.max(0, ...values.map(({ mean, error }) => mean + error[1])) || 1;
    return [kpi, { limit, byId: new Map(values.map((item) => [item.id, item])) }];
  }));
  return (
    <div className="table-scroll">
      <table className="min-800">
        <thead><tr><th style={{ width: "26%" }}>{t("scScenario")}</th>
          {chartKpis.map((kpi) => <th key={kpi}>{t(kpiLabels[kpi])}{kpi === "lost_sales" && ", " + t("units")}</th>)}
        </tr></thead>
        <tbody>{rows.map((item) => {
          const active = item === selected;
          return (
            <tr key={item.scenario_id} className={active ? "selectable selected" : "selectable"}
              onClick={() => onSelect(item.scenario_id)}>
              <td><button type="button" className="row-button" aria-pressed={active}>
                {scenarioLabel(t, item, language)}
                <span className="sub">{showGroup && phrase(t, baseGroup(item.group)) + ", "}{phrase(t, item.visit_schedule)}</span>
              </button></td>
              {chartKpis.map((kpi) => {
                const row = bars[kpi].byId.get(item.scenario_id);
                const unit = item.kpis[kpi]?.unit ?? "";
                if (!row) return <td key={kpi}>{t("unavailable")}</td>;
                const [below, above] = row.error, { limit } = bars[kpi];
                const color = kpi === "lost_sales" ? (active ? "var(--orange)" : "var(--orange-pale)")
                  : active ? "var(--teal)" : "var(--teal-pale)";
                return (
                  <td key={kpi}><Bar share={row.mean / limit} color={color}
                    low={(row.mean - below) / limit} high={(row.mean + above) / limit}
                    value={<span title={t("scCi", { low: format(row.mean - below, unit)!, high: format(row.mean + above, unit)! })}>
                      {format(row.mean, unit)}</span>} /></td>
                );
              })}
            </tr>
          );
        })}</tbody>
      </table>
    </div>
  );
}

function ScenarioFigures({ data, scenario }: { data: ScenarioSet; scenario: ScenarioSummary }) {
  const { t, language } = useLocale();
  const format = kpiFormatter(language);
  const kpi = (name: string) => scenario.kpis[name];
  const value = (name: string) => format(kpi(name)?.mean, kpi(name)?.unit ?? "") ?? t("unavailable");
  const ci = (name: string) => {
    const item = kpi(name);
    const low = format(item?.ci_low, item?.unit ?? "");
    const high = format(item?.ci_high, item?.unit ?? "");
    return low && high ? t("scCi", { low, high }) : undefined;
  };
  const [pLow, pHigh] = data.walk_away_prob.supported_range;
  const lostRange = walkAwayRange(data.scenarios, scenario.scenario_id, "lost_sales");
  const two = (share: number) => share.toLocaleString(language, { minimumFractionDigits: 2 });
  return (
    <Figures items={[
      { label: t("scFillRate"), value: value("fill_rate"), detail: ci("fill_rate") },
      {
        label: t("scLostSales"), value: value("lost_sales"), detail: lostRange
          ? t("scPRange", { low: two(pLow), high: two(pHigh), min: format(lostRange.low, "units")!, max: format(lostRange.high, "units")! })
          : ci("lost_sales") ?? t("scInDays", { days: scenario.horizon_days }),
      },
      { label: t("scNetContribution"), value: value("net_contribution"), detail: t("scNetDetail") },
      {
        label: t("scVisits"), value: value("visits"),
        detail: t("scVisitsDetail", { perWeek: scenario.visits_per_week, days: scenario.horizon_days }),
      },
      { label: t("scRefills"), value: value("product_refills"), detail: ci("product_refills") },
    ]} />
  );
}

function ProductTable({ detail }: { detail: ScenarioDetail }) {
  const { t, language } = useLocale();
  const format = kpiFormatter(language);
  const units = (value: number | null) => format(value, "units") ?? t("unavailable");
  const products = [...detail.products].sort((a, b) => (b.demand ?? 0) - (a.demand ?? 0));
  return (
    <div className="table-scroll tall" tabIndex={0} role="group" aria-label={t("scProductsSubtitle")}>
      <table className="min-800">
        <thead><tr>
          <th style={{ width: "26%" }}>{t("product")}</th>
          <th className="num">{t("scDemand")}</th><th className="num">{t("scFirstChoice")}</th>
          <th className="num">{t("scSubstitute")}</th><th className="num">{t("scLostSales")}</th>
          <th className="num">{t("scStockoutDays")}</th><th className="num">{t("scSlots")}</th>
          <th className="num">{t("scShelfUnits")}</th>
        </tr></thead>
        <tbody>{products.map((item) => (
          <tr key={item.product_id}>
            <th scope="row"><Link to={"/products?product=" + item.product_id}>{item.name}</Link></th>
            <td className="num">{units(item.demand)}</td>
            <td className="num">{units(item.first_choice_sales)}</td>
            <td className="num">{units(item.substitute_sales)}</td>
            <td className="num">{units(item.lost_sales)}</td>
            <td className="num">{units(item.stockout_days)}</td>
            <td className="num">{item.slots || t("scNotOnShelf")}</td>
            <td className="num">{item.shelf_units}</td>
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}

function ScenarioInputs({ data, scenario }: { data: ScenarioSet; scenario: ScenarioSummary }) {
  const { t, language, number } = useLocale();
  const [low, high] = data.walk_away_prob.supported_range;
  const model = data.demand_model;
  const two = (value: number) => value.toLocaleString(language, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return (
    <div style={{ marginTop: 28 }}>
      <h3>{t("scSetup")}</h3>
      <dl className="facts">
        <div><dt>{t("scVisitDays")}</dt><dd>{phrase(t, scenario.visit_schedule)}</dd></div>
        <div><dt>{t("scAllocation")}</dt><dd>{phrase(t, scenario.slot_allocation)}. {t("scShelf", {
          slots: scenario.slots_used, products: scenario.products_on_shelf, units: scenario.shelf_units,
        })}</dd></div>
        <div><dt>{t("scPolicy")}</dt><dd>{phrase(t, scenario.replenishment_policy)}</dd></div>
        <div><dt>{t("scMultiplier")}</dt><dd>×{two(scenario.demand_multiplier)}, p = {two(scenario.walk_away_prob)}</dd></div>
        <div><dt>{t("scScenario")}</dt><dd>{scenario.scenario_id}: {scenario.description.replace("IE-2 DP", "Optimized").replaceAll("IE-2 ", "")}</dd></div>
      </dl>
      <details style={{ marginTop: 14 }}>
        <summary>{t("scInputs")}</summary>
        <dl className="facts">
          <div><dt>{t("scDataSource")}</dt><dd>{phrase(t, data.data_source)}</dd></div>
          <div><dt>{t("scDemandModel")}</dt><dd>{t("scDemandModelValue", {
            distribution: phrase(t, model.distribution), products: model.products,
            factor: two(model.weekend_factor), sd: two(model.weekend_sd),
          })}</dd></div>
          <div><dt>{t("scWalkAway")}</dt><dd>{t("scWalkAwayValue", {
            value: two(data.walk_away_prob.value), low: two(low), high: two(high),
          })}, {phrase(t, data.walk_away_prob.kind)}</dd></div>
          <div><dt>{t("scHorizon")}</dt><dd>{t("scHorizonValue", {
            days: data.horizon_days, reps: number(data.replications), start: phrase(t, data.start),
          })}</dd></div>
        </dl>
        <h3 style={{ marginTop: 18 }}>{t("scAssumptions")}</h3>
        <ul>{data.assumptions.map((item) => <li key={item}>{phrase(t, item)}</li>)}</ul>
        <p className="small"><b>{t("scHowToRead")}:</b> {phrase(t, data.how_to_read)}</p>
      </details>
    </div>
  );
}
