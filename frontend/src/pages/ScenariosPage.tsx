import { CalendarClock, PackageX, ShoppingCart, Wallet } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ErrorBar, Tooltip, XAxis, YAxis } from "recharts";
import type { ScenarioDetail, ScenarioSet, ScenarioSummary } from "../api/types";
import { ChartFrame, chartColors, chartTooltipStyle } from "../components/charts/ChartFrame";
import { ProductLabel } from "../components/common/ProductLabel";
import { EmptyState, KpiCard, LoadState, SectionCard, StatusBadge } from "../components/common/Ui";
import { useResource, type Resource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import type { MessageKey } from "../i18n/messages";
import {
  chartKpis, kpiChartRows, kpiFormatter, scenarioGroups, scenariosInGroup, walkAwayRange, type ChartKpi,
} from "../utils/scenarioPresentation";

const DEFAULT_SCENARIO = "A_visits_5";
const kpiLabels: Record<ChartKpi, MessageKey> = {
  fill_rate: "scFillRate",
  lost_sales: "scLostSales",
  net_contribution: "scNetContribution",
  product_refills: "scRefills",
};

export function ScenariosPage() {
  const { t } = useLocale();
  const list = useResource("scenarios", workspace.scenarios);
  if (list.state.status !== "ready") {
    return <SectionCard title={t("scSavedResults")}><ScenarioLoadState resource={list} loading={t("scLoading")} /></SectionCard>;
  }
  if (!list.state.data.scenarios.length) {
    return <SectionCard title={t("scSavedResults")}><EmptyState>{t("scNone")}</EmptyState></SectionCard>;
  }
  return <ScenarioWorkspace data={list.state.data} />;
}

// A 503 here means the saved files are missing, not that the database is down.
function ScenarioLoadState({ resource, loading }: { resource: Resource<unknown>; loading: string }) {
  const { t } = useLocale();
  const { state, retry } = resource;
  if (state.status === "error" && state.message === "errorDatabase") {
    return <div className="notice load-error" role="alert">
      <span>{t("scUnavailable")}</span>
      <button type="button" className="btn btn-ghost" onClick={retry}>{t("retry")}</button>
    </div>;
  }
  return <LoadState resource={resource} loading={loading} missing={t("scGone")} />;
}

function ScenarioWorkspace({ data }: { data: ScenarioSet }) {
  const { t, language, number } = useLocale();
  const [params, setParams] = useSearchParams();
  const groups = scenarioGroups(data.scenarios);
  const requestedGroup = params.get("group");
  const group = requestedGroup === "all" ? null : groups.includes(requestedGroup ?? "") ? requestedGroup : groups[0];
  const rows = scenariosInGroup(data.scenarios, group);
  const ids = new Set(data.scenarios.map((item) => item.scenario_id));
  const requested = params.get("scenario");
  const selectedId = requested && ids.has(requested) ? requested
    : ids.has(DEFAULT_SCENARIO) && rows.some((item) => item.scenario_id === DEFAULT_SCENARIO) ? DEFAULT_SCENARIO
      : rows[0].scenario_id;
  const selected = data.scenarios.find((item) => item.scenario_id === selectedId)!;
  const metric = chartKpis.find((item) => item === params.get("metric")) ?? "fill_rate";
  const detail = useResource("scenario:" + selectedId, (signal) => workspace.scenario(selectedId, signal));
  const format = kpiFormatter(language);

  function update(changes: Record<string, string | null>) {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(changes)) {
      if (value === null) next.delete(key); else next.set(key, value);
    }
    setParams(next, { replace: true });
  }

  return (
    <>
      <SectionCard className="forecast-controls">
        <label className="field">
          <span>{t("scGroup")}</span>
          <select value={group ?? "all"} onChange={(event) => update({ group: event.target.value, scenario: null })}>
            {groups.map((name) => <option key={name} value={name}>{name}</option>)}
            <option value="all">{t("scAllGroups")}</option>
          </select>
        </label>
        <StatusBadge tone="amber" dot>{t("scModelGenerated")}</StatusBadge>
        <span className="text-muted">{t("scReadOnly")}</span>
      </SectionCard>

      <ScenarioKpis data={data} scenario={selected} />

      <SectionCard title={t("scCompare")}
        subtitle={t("scCompareSubtitle", { reps: number(data.replications), days: data.horizon_days })}>
        <div className="table-scroll">
          <table className="data-table">
            <thead><tr>
              <th>{t("scScenario")}</th>
              <th className="numeric">{t("scPerWeek")}</th>
              <th className="numeric">{t("scFillRate")}</th>
              <th className="numeric">{t("scLostSales")}</th>
              <th className="numeric">{t("scNetContribution")}</th>
              <th className="numeric">{t("scRefills")}</th>
            </tr></thead>
            <tbody>
              {rows.map((item) => (
                <tr key={item.scenario_id}
                  className={"selectable" + (item.scenario_id === selectedId ? " selected" : "")}
                  aria-selected={item.scenario_id === selectedId}
                  tabIndex={0}
                  onClick={() => update({ scenario: item.scenario_id })}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      update({ scenario: item.scenario_id });
                    }
                  }}>
                  <td><strong>{item.description}</strong><div className="text-muted">{item.scenario_id}</div></td>
                  <td className="numeric">{item.visits_per_week}</td>
                  {(["fill_rate", "lost_sales", "net_contribution", "product_refills"] as const).map((kpi) => (
                    <td key={kpi} className="numeric">
                      {format(item.kpis[kpi]?.mean, item.kpis[kpi]?.unit ?? "") ?? t("unavailable")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      <SectionCard title={t("scChart", { metric: t(kpiLabels[metric]) })} subtitle={t("scChartNote")}
        action={
          <label className="field">
            <span>{t("scChartMetric")}</span>
            <select value={metric} onChange={(event) => update({ metric: event.target.value })}>
              {chartKpis.map((kpi) => <option key={kpi} value={kpi}>{t(kpiLabels[kpi])}</option>)}
            </select>
          </label>
        }>
        {group ? <ScenarioChart scenarios={rows} metric={metric} selectedId={selectedId} />
          : <EmptyState>{t("scChartPickGroup")}</EmptyState>}
      </SectionCard>

      <SectionCard title={t("scProducts", { scenario: selected.description })} subtitle={t("scProductsSubtitle")}>
        <ScenarioLoadState resource={detail} loading={t("scLoadingOne")} />
        {detail.state.status === "ready" && <ProductTable detail={detail.state.data} />}
      </SectionCard>

      <ScenarioInputs data={data} scenario={selected} />
    </>
  );
}

function ScenarioKpis({ data, scenario }: { data: ScenarioSet; scenario: ScenarioSummary }) {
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
  const lostDetail = lostRange
    ? t("scPRange", { low: pLow, high: pHigh, min: format(lostRange.low, "units")!, max: format(lostRange.high, "units")! })
    : ci("lost_sales");

  return (
    <div className="kpi-grid">
      <KpiCard label={t("scFillRate")} value={value("fill_rate")} detail={ci("fill_rate")} icon={<ShoppingCart />} />
      <KpiCard label={t("scLostSales")} value={value("lost_sales")} tone="amber"
        detail={lostDetail ?? t("scInDays", { days: scenario.horizon_days })} icon={<PackageX />} />
      <KpiCard label={t("scNetContribution")} value={value("net_contribution")} tone="green"
        detail={t("scNetDetail")} icon={<Wallet />} />
      <KpiCard label={t("scVisits")} value={value("visits")} tone="neutral"
        detail={t("scVisitsDetail", { perWeek: scenario.visits_per_week, days: scenario.horizon_days })} icon={<CalendarClock />} />
    </div>
  );
}

function ScenarioChart({ scenarios, metric, selectedId }: { scenarios: ScenarioSummary[]; metric: ChartKpi; selectedId: string }) {
  const { t, language } = useLocale();
  const format = kpiFormatter(language);
  const rows = kpiChartRows(scenarios, metric);
  const unit = scenarios[0]?.kpis[metric]?.unit ?? "";
  if (!rows.length) return <EmptyState>{t("unavailable")}</EmptyState>;
  return (
    <ChartFrame height={Math.max(160, rows.length * 34 + 40)} label={t("scChart", { metric: t(kpiLabels[metric]) })}>
      <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 24, top: 4, bottom: 4 }}>
        <CartesianGrid horizontal={false} stroke="#e9effb" />
        <XAxis type="number" axisLine={false} tickLine={false} tickFormatter={(value: number) => format(value, unit) ?? ""}
          domain={unit === "share" ? [0, 1] : [0, "auto"]} />
        <YAxis type="category" dataKey="label" width={260} axisLine={false} tickLine={false} tick={{ fontSize: 11 }} />
        <Tooltip contentStyle={chartTooltipStyle} isAnimationActive={false} cursor={{ fill: "#f2f6ff" }}
          formatter={(value) => [format(typeof value === "number" ? value : null, unit) ?? t("unavailable"), t(kpiLabels[metric])]} />
        <Bar dataKey="mean" name={t(kpiLabels[metric])} isAnimationActive={false} radius={[0, 4, 4, 0]} barSize={18}
          shape={(props: { x?: number; y?: number; width?: number; height?: number; payload?: { id: string } }) => (
            <rect x={props.x} y={props.y} width={Math.max(0, props.width ?? 0)} height={props.height} rx={4}
              fill={props.payload?.id === selectedId ? chartColors.blue : chartColors.pale} />
          )}>
          <ErrorBar dataKey="error" width={6} stroke={chartColors.slate} direction="x" />
        </Bar>
      </BarChart>
    </ChartFrame>
  );
}

function ProductTable({ detail }: { detail: ScenarioDetail }) {
  const { t, language } = useLocale();
  const format = kpiFormatter(language);
  const units = (value: number | null) => format(value, "units") ?? t("unavailable");
  const products = [...detail.products].sort((a, b) => (b.demand ?? 0) - (a.demand ?? 0));
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead><tr>
          <th>{t("product")}</th>
          <th className="numeric">{t("scDemand")}</th>
          <th className="numeric">{t("scFirstChoice")}</th>
          <th className="numeric">{t("scSubstitute")}</th>
          <th className="numeric">{t("scLostSales")}</th>
          <th className="numeric">{t("scStockoutDays")}</th>
          <th className="numeric">{t("scSlots")}</th>
          <th className="numeric">{t("scShelfUnits")}</th>
        </tr></thead>
        <tbody>
          {products.map((item) => (
            <tr key={item.product_id}>
              <td><ProductLabel product={{ id: String(item.product_id), name: item.name }} /></td>
              <td className="numeric">{units(item.demand)}</td>
              <td className="numeric">{units(item.first_choice_sales)}</td>
              <td className="numeric">{units(item.substitute_sales)}</td>
              <td className="numeric">{units(item.lost_sales)}</td>
              <td className="numeric">{units(item.stockout_days)}</td>
              <td className="numeric">{item.slots ? item.slots : <StatusBadge tone="amber">{t("scNotOnShelf")}</StatusBadge>}</td>
              <td className="numeric">{item.shelf_units}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ScenarioInputs({ data, scenario }: { data: ScenarioSet; scenario: ScenarioSummary }) {
  const { t, number } = useLocale();
  const [low, high] = data.walk_away_prob.supported_range;
  const model = data.demand_model;
  return (
    <SectionCard title={t("scInputs")}>
      <dl className="saved-metadata">
        <div><dt>{t("scSetup")} · {scenario.scenario_id}</dt><dd>{t("scSetupValue", {
          schedule: scenario.visit_schedule, allocation: scenario.slot_allocation, policy: scenario.replenishment_policy,
          multiplier: scenario.demand_multiplier, p: scenario.walk_away_prob,
        })}</dd></div>
        <div><dt>{t("scDataSource")}</dt><dd>{data.data_source}</dd></div>
        <div><dt>{t("scDemandModel")}</dt><dd>{model.distribution} · {model.products} · weekend ×{model.weekend_factor.toFixed(2)}, sd {model.weekend_sd}</dd></div>
        <div><dt>{t("scWalkAway")} · {data.walk_away_prob.kind}</dt><dd>{t("scWalkAwayValue", { value: data.walk_away_prob.value, low, high })}</dd></div>
        <div><dt>{t("scHorizon")}</dt><dd>{t("scHorizonValue", { days: data.horizon_days, reps: number(data.replications), start: data.start })}</dd></div>
      </dl>
      <h3 className="text-muted">{t("scAssumptions")}</h3>
      <ul className="result-warnings">{data.assumptions.map((item) => <li key={item}>{item}</li>)}</ul>
      <p className="text-muted"><strong>{t("scHowToRead")}:</strong> {data.how_to_read}</p>
    </SectionCard>
  );
}
