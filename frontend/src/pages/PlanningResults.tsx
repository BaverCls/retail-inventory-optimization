import { Boxes, Ruler, Wallet } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import type { Algorithm, OptimizationDetail } from "../api/types";
import { ProductLabel } from "../components/common/ProductLabel";
import { AwaitingIntegration, EmptyState, KpiCard, LoadState, SectionCard, StatusBadge } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { decimal, historicalDate, number, ratio } from "../utils/format";

const algorithmLabels: Record<Algorithm, string> = {
  greedy: "Greedy",
  dynamic_programming: "Dynamic Programming",
};

const sourceLabels = {
  observed: "Observed",
  derived: "Derived",
  model_generated: "Model-generated",
  assumed: "Assumed",
  ie2_supplied: "Supplied by IE-2",
};

const exclusionLabels: Record<string, string> = {
  no_preferred_model: "No preferred model",
  preferred_future_unavailable: "Preferred-model future forecast unavailable",
  incomplete_preferred_future_series: "Preferred-model forecast series incomplete",
  missing_forecast_product: "No saved forecast record",
  did_not_converge: "Model did not converge",
  model_failed: "A model evaluation failed",
};

function titleForReason(reason: string) {
  return exclusionLabels[reason] ?? reason.replaceAll("_", " ");
}

function measureRuntime(ns: number) {
  const [value, unit] = ns >= 1_000_000 ? [ns / 1_000_000, "ms"] : ns >= 1000 ? [ns / 1000, "µs"] : [ns, "ns"];
  return Number(value).toLocaleString("en-US", { maximumFractionDigits: 2 }) + " " + unit;
}

export function AssortmentTab() {
  const [params, setParams] = useSearchParams();
  const list = useResource("optimization-runs", workspace.optimizationRuns);
  const page = list.state.status === "ready" ? list.state.data : null;
  const requestedRun = params.get("run");
  const runId = page ? requestedRun ?? page.items[0]?.run_id ?? null : null;
  const detail = useResource(runId, (signal) => workspace.optimizationRun(runId!, signal));

  if (!page) {
    return <SectionCard title="Saved Assortment Runs">
      <LoadState resource={list} loading="Loading saved assortment runs…" />
    </SectionCard>;
  }

  if (!runId) {
    return <SectionCard title="Saved Assortment Runs"><EmptyState>No optimization runs are saved.</EmptyState></SectionCard>;
  }

  return (
    <>
      <SectionCard className="forecast-controls">
        <label className="field">
          <span>Saved optimization run</span>
          <select value={runId} onChange={(event) => {
            const next = new URLSearchParams(params);
            next.set("run", event.target.value);
            setParams(next);
          }}>
            {!page.items.some((item) => item.run_id === runId) && <option value={runId}>{runId}</option>}
            {page.items.map((item) => (
              <option key={item.run_id} value={item.run_id}>
                {historicalDate(item.created_at)} · {item.run_id.slice(0, 8)} · {item.approval_status}
              </option>
            ))}
          </select>
        </label>
        {detail.state.status === "ready" && (
          <RunApprovalBadge status={detail.state.data.approval_status} />
        )}
        {page.total > page.items.length && <span className="text-muted">Showing the latest {page.items.length} runs</span>}
      </SectionCard>
      <LoadState resource={detail} loading="Loading assortment comparison…" missing="This saved optimization run is unavailable." />
      {detail.state.status === "ready" && <AssortmentResult data={detail.state.data} />}
    </>
  );
}

function AssortmentResult({ data }: { data: OptimizationDetail }) {
  const capacityUnit = data.capacity_unit.replaceAll("_", " ");
  const contributionUnit = data.contribution_unit.replaceAll("_", " ");
  const exact = data.results.find(({ algorithm }) => algorithm === "dynamic_programming");
  const greedy = data.results.find(({ algorithm }) => algorithm === "greedy");
  const exactIds = new Set(exact?.selected_product_ids);
  const greedyIds = new Set(greedy?.selected_product_ids);
  const sources = [
    ["Contribution", data.provenance.contribution],
    ["Product capacity requirements", data.provenance.capacity_requirement],
    ["Total capacity budget", data.provenance.total_capacity],
  ] as const;

  return (
    <>
      <div className="kpi-grid three-kpis">
        <KpiCard label="Selected Products" value={exact?.selected_count ?? "Unavailable"}
          detail={data.candidate_count + " candidates · Dynamic Programming"} icon={<Boxes />} />
        <KpiCard label="Capacity Used" value={exact?.capacity_used ?? "Unavailable"}
          detail={"of " + number(data.total_capacity) + " " + capacityUnit} icon={<Ruler />} />
        <KpiCard label="Objective Value" value={exact ? decimal(exact.objective_value) : "Unavailable"}
          detail={contributionUnit + " · Dynamic Programming"} icon={<Wallet />} />
      </div>
      <SectionCard title="Algorithm Comparison" subtitle={"Saved objectives in " + contributionUnit}>
        {data.results.length ? (
          <div className="table-scroll">
            <table className="data-table plan-table">
              <thead><tr><th>Algorithm</th><th className="numeric">Objective</th><th className="numeric">Selected</th>
                <th className="numeric">Capacity Used</th><th className="numeric">Utilization</th><th className="numeric">Runtime</th></tr></thead>
              <tbody>
                {data.results.map((row) => (
                  <tr key={row.algorithm}>
                    <td><strong>{algorithmLabels[row.algorithm]}</strong></td>
                    <td className="numeric">{decimal(row.objective_value)}</td>
                    <td className="numeric">{number(row.selected_count)}</td>
                    <td className="numeric">{row.capacity_used} / {data.total_capacity}</td>
                    <td className="numeric">{ratio(row.capacity_utilization)}</td>
                    <td className="numeric">{measureRuntime(row.runtime_ns)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <EmptyState>No algorithm results are saved for this run.</EmptyState>}
        <p className="text-muted">
          Objective gap {decimal(data.objective_difference)} {contributionUnit} · Relative gap {ratio(data.relative_objective_gap)}.
          {" "}Runtimes are measurements from this run.
        </p>
      </SectionCard>
      <SectionCard title="Optimization Inputs">
        <p>{data.provenance.candidate_policy}.</p>
        <dl className="saved-metadata">
          {sources.map(([name, source]) => (
            <div key={name}><dt>{name} · {sourceLabels[source.kind]}</dt><dd>{source.description}</dd></div>
          ))}
          <div><dt>Run ID</dt><dd>{data.run_id}</dd></div>
          {data.approval_reference && <div><dt>Approval reference</dt><dd>{data.approval_reference}</dd></div>}
          {data.source_forecast_run && (
            <div>
              <dt>Source forecast · {data.source_forecast_run.horizon_weeks}-week horizon from {historicalDate(data.source_forecast_run.anchor_week)}</dt>
              <dd>{data.source_forecast_run.run_id}</dd>
            </div>
          )}
          {data.source_visited_at && <div><dt>Source visit</dt><dd>{historicalDate(data.source_visited_at)}</dd></div>}
        </dl>
        {data.warnings.length > 0 && <ul className="notice result-warnings">{data.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul>}
      </SectionCard>
      <SectionCard title="Assortment Results">
        {data.candidates.length ? (
          <div className="table-scroll">
            <table className="data-table plan-table">
              <thead><tr><th>Product</th><th className="numeric">Contribution</th><th className="numeric">Required Capacity</th>
                <th>Greedy Selected</th><th>DP Selected</th></tr></thead>
              <tbody>
                {data.candidates.map((item) => (
                  <tr key={item.product_id}>
                    <td><Link to={"/products?product=" + item.product_id}>
                      <ProductLabel product={{ id: String(item.product_id), name: item.product_name || "Product " + item.product_id }} />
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
        ) : <EmptyState>No candidates are recorded for this run.</EmptyState>}
      </SectionCard>
      {data.exclusions.length > 0 && (
        <SectionCard title="Excluded Candidates" subtitle="Products with unavailable optimization inputs">
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>Product ID</th><th>Reason</th></tr></thead>
              <tbody>
                {data.exclusions.map(({ product_id, reason, detail }) => (
                  <tr key={product_id}><td><Link to={"/products?product=" + product_id}>{product_id}</Link></td>
                    <td>{titleForReason(reason)}{detail && " · " + titleForReason(detail)}</td></tr>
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
  const provisional = status === "provisional";
  return <StatusBadge tone={provisional ? "amber" : "green"} dot>
    {provisional ? "Provisional · Pending IE-2 approval" : "Approved"}
  </StatusBadge>;
}

function SelectionBadge({ selected }: { selected?: boolean }) {
  return <StatusBadge tone={selected ? "green" : "neutral"}>
    {selected === undefined ? "Unavailable" : selected ? "Yes" : "No"}
  </StatusBadge>;
}

export function ReplenishmentTab() {
  return <AwaitingIntegration title="(s,S) Replenishment">
    Saved replenishment results will appear here once IE-2 supplies the policy output and confirms its integration contract.
  </AwaitingIntegration>;
}
