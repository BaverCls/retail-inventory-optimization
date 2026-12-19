import { Boxes, Ruler, Wallet } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import type { OptimizationDetail } from "../api/types";
import { ProductLabel } from "../components/common/ProductLabel";
import { EmptyState, KpiCard, LoadState, SectionCard, StatusBadge } from "../components/common/Ui";
import { IE2Results } from "./IE2Results";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import { knownLabel, type MessageKey, type Translate } from "../i18n/messages";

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

export function AssortmentTab() {
  const { t } = useLocale();
  const [legacy, setLegacy] = useState(false);
  return <>
    <div><button className="btn btn-ghost" type="button" onClick={() => setLegacy(!legacy)}>
      {t(legacy ? "ie2Assortment" : "ie2Legacy")}
    </button></div>
    {legacy ? <LegacyAssortment /> : <IE2Results />}
  </>;
}

function LegacyAssortment() {
  const { t, historicalDate, number } = useLocale();
  const [params, setParams] = useSearchParams();
  const list = useResource("optimization-runs", workspace.optimizationRuns);
  const page = list.state.status === "ready" ? list.state.data : null;
  const requestedRun = params.get("run");
  const runId = page ? requestedRun ?? page.items[0]?.run_id ?? null : null;
  const detail = useResource(runId, (signal) => workspace.optimizationRun(runId!, signal));

  if (!page) {
    return <SectionCard title={t("savedAssortment")}>
      <p className="text-muted">{t("legacyAssortmentNotice")}</p>
      <LoadState resource={list} loading={t("loadingAssortments")} />
    </SectionCard>;
  }

  if (!runId) {
    return <SectionCard title={t("savedAssortment")}>
      <p className="text-muted">{t("legacyAssortmentNotice")}</p>
      <EmptyState>{t("noAssortmentRuns")}</EmptyState>
    </SectionCard>;
  }

  return (
    <>
      <SectionCard className="forecast-controls">
        <label className="field">
          <span>{t("savedOptimizationRun")}</span>
          <select value={runId} onChange={(event) => {
            const next = new URLSearchParams(params);
            next.set("run", event.target.value);
            setParams(next);
          }}>
            {!page.items.some((item) => item.run_id === runId) && <option value={runId}>{runId}</option>}
            {page.items.map((item) => (
              <option key={item.run_id} value={item.run_id}>
                {historicalDate(item.created_at)} · {item.run_id.slice(0, 8)} · {t(item.approval_status)}
              </option>
            ))}
          </select>
        </label>
        {detail.state.status === "ready" && (
          <RunApprovalBadge status={detail.state.data.approval_status} />
        )}
        {page.total > page.items.length && <span className="text-muted">{t("latestRuns", { count: number(page.items.length) })}</span>}
      </SectionCard>
      <p className="text-muted">{t("legacyAssortmentNotice")}</p>
      <LoadState resource={detail} loading={t("loadingAssortmentResult")} missing={t("assortmentGone")} />
      {detail.state.status === "ready" && <AssortmentResult data={detail.state.data} />}
    </>
  );
}

function AssortmentResult({ data }: { data: OptimizationDetail }) {
  const { t, decimal, historicalDate, number, ratio, metric } = useLocale();
  const capacityUnit = data.capacity_unit === "recorded_slot_positions" ? t("recorded_slot_positions") : data.capacity_unit;
  const contributionUnit = data.contribution_unit === "forecast_sales_units" ? t("forecast_sales_units") : data.contribution_unit;
  const exact = data.results.find(({ algorithm }) => algorithm === "dynamic_programming");
  const greedy = data.results.find(({ algorithm }) => algorithm === "greedy");
  const exactIds = new Set(exact?.selected_product_ids);
  const greedyIds = new Set(greedy?.selected_product_ids);
  const sources = [
    ["contribution", data.provenance.contribution],
    ["requirements", data.provenance.capacity_requirement],
    ["totalBudget", data.provenance.total_capacity],
  ] as const;

  function describe(text: string) {
    const key = data.mode === "forecast_demo" ? demoDescriptions.get(text) : undefined;
    return key ? t(key) : text;
  }

  return (
    <>
      <div className="kpi-grid three-kpis">
        <KpiCard label={t("selectedProducts")} value={exact ? number(exact.selected_count) : t("unavailable")}
          detail={t("candidateSummary", { count: number(data.candidate_count), algorithm: t("dynamic_programming") })} icon={<Boxes />} />
        <KpiCard label={t("capacityUsed")} value={exact ? number(exact.capacity_used) : t("unavailable")}
          detail={t("budgetOf", { count: number(data.total_capacity), unit: capacityUnit })} icon={<Ruler />} />
        <KpiCard label={t("objectiveValue")} value={exact ? decimal(exact.objective_value) : t("unavailable")}
          detail={contributionUnit + " · " + t("dynamic_programming")} icon={<Wallet />} />
      </div>
      <SectionCard title={t("compareAlgorithms")} subtitle={t("compareUnits", { unit: contributionUnit })}>
        {data.results.length ? (
          <div className="table-scroll">
            <table className="data-table plan-table">
              <thead><tr><th>{t("algorithm")}</th><th className="numeric">{t("objective")}</th><th className="numeric">{t("selected")}</th>
                <th className="numeric">{t("capacityUsed")}</th><th className="numeric">{t("utilization")}</th><th className="numeric">{t("runtime")}</th></tr></thead>
              <tbody>
                {data.results.map((row) => (
                  <tr key={row.algorithm}>
                    <td><strong>{t(row.algorithm)}</strong></td>
                    <td className="numeric">{decimal(row.objective_value)}</td>
                    <td className="numeric">{number(row.selected_count)}</td>
                    <td className="numeric">{number(row.capacity_used)} / {number(data.total_capacity)}</td>
                    <td className="numeric">{ratio(row.capacity_utilization)}</td>
                    <td className="numeric">{measureRuntime(row.runtime_ns, metric)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <EmptyState>{t("noAlgorithmResults")}</EmptyState>}
        <p className="text-muted">
          {t("objectiveGapText", { gap: decimal(data.objective_difference), unit: contributionUnit, relative: ratio(data.relative_objective_gap) })}
        </p>
      </SectionCard>
      <SectionCard title={t("optimizationInputs")}>
        <p>{describe(data.provenance.candidate_policy)}</p>
        <dl className="saved-metadata">
          {sources.map(([name, source]) => (
            <div key={name}><dt>{t(name)} · {t(source.kind)}</dt><dd>{describe(source.description)}</dd></div>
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
        {data.warnings.length > 0 && <ul className="notice result-warnings">{data.warnings.map((warning) => <li key={warning}>{warningText(t, warning, data.excluded_count, number)}</li>)}</ul>}
      </SectionCard>
      <SectionCard title={t("assortmentResults")}>
        {data.candidates.length ? (
          <div className="table-scroll">
            <table className="data-table plan-table">
              <thead><tr><th>{t("product")}</th><th className="numeric">{t("contribution")}</th><th className="numeric">{t("requiredCapacity")}</th>
                <th>{t("greedySelected")}</th><th>{t("dpSelected")}</th></tr></thead>
              <tbody>
                {data.candidates.map((item) => (
                  <tr key={item.product_id}>
                    <td><Link to={"/products?product=" + item.product_id}>
                      <ProductLabel product={{ id: String(item.product_id), name: item.product_name || t("productWithId", { id: item.product_id }) }} />
                    </Link></td>
                    <td className="numeric">{decimal(item.contribution)}</td>
                    <td className="numeric">{number(item.capacity_requirement)}</td>
                    <td><SelectionBadge selected={greedy && greedyIds.has(item.product_id)} /></td>
                    <td><SelectionBadge selected={exact && exactIds.has(item.product_id)} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <EmptyState>{t("noCandidates")}</EmptyState>}
      </SectionCard>
      {data.exclusions.length > 0 && (
        <SectionCard title={t("excludedCandidates")} subtitle={t("exclusionSubtitle")}>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>{t("productId")}</th><th>{t("reason")}</th></tr></thead>
              <tbody>
                {data.exclusions.map(({ product_id, reason, detail }) => (
                  <tr key={product_id}><td><Link to={"/products?product=" + product_id}>{product_id}</Link></td>
                    <td>{knownLabel(t, reason)}{detail && " · " + knownLabel(t, detail)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>
      )}
    </>
  );
}

function RunApprovalBadge({ status }: { status: OptimizationDetail["approval_status"] }) {
  const { t } = useLocale();
  const provisional = status === "provisional";
  return <StatusBadge tone={provisional ? "amber" : "green"} dot>
    {provisional ? t("pendingApproval") : t("approved")}
  </StatusBadge>;
}

function SelectionBadge({ selected }: { selected?: boolean }) {
  const { t } = useLocale();
  return <StatusBadge tone={selected ? "green" : "neutral"}>
    {t(selected === undefined ? "unavailable" : selected ? "yes" : "no")}
  </StatusBadge>;
}

export function ReplenishmentTab() {
  return <IE2Results replenishment />;
}
