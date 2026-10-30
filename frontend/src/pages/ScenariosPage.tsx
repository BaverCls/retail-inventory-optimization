import { useRef, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Box,
  CircleHelp,
  Info,
  Play,
  RotateCcw,
  SlidersHorizontal,
  TriangleAlert,
} from "lucide-react";
import { ChartFrame, chartTooltipStyle } from "../components/charts/ChartFrame";
import { ChartExplorer } from "../components/charts/ChartExplorer";
import {
  KpiCard,
  Notice,
  PageHeader,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import {
  scenarioOptions,
  scenarioProfile,
  scenarios,
} from "../data/mock/scenarios";
import type {
  ScenarioConfiguration,
  ScenarioSummary,
} from "../types/scenarios";
import { money } from "../utils/format";
import {
  findScenarioFixture,
  scenarioConfigurationsMatch,
} from "../utils/mockSelection";
import "./scenarios.css";

const configurationFields: {
  key: keyof ScenarioConfiguration;
  label: string;
}[] = [
  { key: "assortment", label: "Assortment" },
  { key: "reorderPoint", label: "Reorder Point (s)" },
  { key: "targetStock", label: "Target Stock Level (S)" },
  { key: "leadTime", label: "Lead Time" },
  { key: "period", label: "Simulation Period" },
];

export function ScenariosPage() {
  const [preset, setPreset] = useState(scenarios[1].id);
  const [name, setName] = useState(scenarios[1].name);
  const [configuration, setConfiguration] = useState<ScenarioConfiguration>({
    ...scenarios[1].configuration,
  });
  const [result, setResult] = useState(scenarios[1]);
  const [message, setMessage] = useState("");
  const comparisonRef = useRef<HTMLDivElement>(null);
  const peers = scenarios.filter((scenario) => scenario.id !== result.id);
  const comparisonData = scenarioProfile.map((row) => ({
    ...row,
    label: row.metric,
  }));
  const hasDraftChanges =
    !scenarioConfigurationsMatch(configuration, result.configuration) ||
    name.trim() !== result.name;

  function loadPreset(
    scenario: ScenarioSummary,
    showResult = true,
    scrollToResult = false,
  ) {
    setPreset(scenario.id);
    setName(scenario.name);
    setConfiguration({ ...scenario.configuration });
    setMessage(
      showResult ? `${scenario.name} loaded from saved comparison data.` : "",
    );
    if (showResult) setResult(scenario);
    if (scrollToResult)
      comparisonRef.current?.scrollIntoView({ block: "start" });
  }

  function runScenario() {
    const match = findScenarioFixture(scenarios, configuration);
    if (!match) {
      setMessage(
        "No saved result matches these parameters. Choose a scenario preset to view its predefined comparison.",
      );
      return;
    }
    setResult({ ...match, name: name.trim() || match.name });
    setPreset(match.id);
    setMessage(
      `Loaded the predefined ${match.shortName.toLowerCase()} result. No simulation was executed.`,
    );
  }

  return (
    <div className="scenario-page">
      <PageHeader
        eyebrow="Decision support system / What-if scenarios"
        title="Scenario Analysis"
        description="Compare inventory policies, assortment choices, and shelf constraints across saved scenarios."
        actions={
          <StatusBadge tone="blue">
            <SlidersHorizontal size={14} /> Scenario comparison
          </StatusBadge>
        }
      />

      <SectionCard
        title={
          <>
            <SlidersHorizontal size={19} /> Scenario Configuration
          </>
        }
        subtitle="Choose a saved policy configuration and compare its results."
        action={
          <label className="scenario-preset">
            <span className="sr-only">Scenario preset</span>
            <select
              className="control"
              value={preset}
              onChange={(event) =>
                loadPreset(
                  scenarios.find(
                    (scenario) => scenario.id === event.target.value,
                  )!,
                )
              }
            >
              {scenarios.map((scenario) => (
                <option key={scenario.id} value={scenario.id}>
                  {scenario.shortName} preset
                </option>
              ))}
            </select>
          </label>
        }
      >
        <form
          onSubmit={(event) => {
            event.preventDefault();
            runScenario();
          }}
        >
          <div className="scenario-fields">
            <label className="field-label">
              Scenario Name
              <input
                className="control"
                value={name}
                onChange={(event) => setName(event.target.value)}
                maxLength={80}
              />
            </label>
            {configurationFields.map(({ key, label }) => (
              <label className="field-label" key={key}>
                {label}
                <select
                  className="control"
                  value={configuration[key]}
                  onChange={(event) =>
                    setConfiguration((current) => ({
                      ...current,
                      [key]: event.target.value,
                    }))
                  }
                >
                  {scenarioOptions[key].map((option) => (
                    <option key={option}>{option}</option>
                  ))}
                </select>
              </label>
            ))}
          </div>
          <div className="scenario-form-footer">
            <p className="text-muted">
              <Info size={14} /> Loads a predefined result for matching
              parameters.
            </p>
            <div className="scenario-buttons">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => loadPreset(scenarios[0], true)}
              >
                <RotateCcw size={15} /> Reset to Baseline
              </button>
              <button type="submit" className="btn btn-primary">
                <Play size={14} /> View Saved Result
              </button>
            </div>
          </div>
        </form>
        {message && <Notice>{message}</Notice>}
      </SectionCard>

      <div className="scenario-comparison-heading" ref={comparisonRef}>
        <h2>
          Scenario Sensitivity &amp; Comparison{" "}
          <StatusBadge>3 saved scenarios</StatusBadge>
        </h2>
        <div
          className="scenario-legend"
          role="group"
          aria-label="Viewed scenario"
        >
          {scenarios.map((scenario) => (
            <button
              key={scenario.id}
              type="button"
              aria-pressed={result.id === scenario.id}
              onClick={() => loadPreset(scenario)}
            >
              <i style={{ background: scenario.color }} />
              View {scenario.shortName}
            </button>
          ))}
        </div>
      </div>
      <div className="scenario-current">
        <span>
          Viewing <strong>{result.name}</strong>
        </span>
        <span>
          {result.configuration.reorderPoint} · S:{" "}
          {result.configuration.targetStock} · lead time:{" "}
          {result.configuration.leadTime} · {result.configuration.period}
        </span>
        {hasDraftChanges && (
          <StatusBadge tone="amber">
            Configuration changes not applied
          </StatusBadge>
        )}
        {hasDraftChanges && (
          <button
            type="button"
            className="text-link"
            onClick={() => loadPreset(result)}
          >
            Restore viewed configuration
          </button>
        )}
      </div>
      <div className="kpi-grid scenario-kpis">
        <KpiCard
          label="Overall Service Level"
          value={`${result.serviceLevel}%`}
          tone="green"
          badge={<StatusBadge tone="green">{result.shortName}</StatusBadge>}
          detail={
            <>
              {peers.map((scenario) => (
                <span key={scenario.id}>
                  {scenario.shortName}
                  <strong>{scenario.serviceLevel}%</strong>
                </span>
              ))}
            </>
          }
        />
        <KpiCard
          label="Estimated Lost Sales"
          value={money(result.lostSales)}
          tone="green"
          detail={
            <>
              {peers.map((scenario) => (
                <span key={scenario.id}>
                  {scenario.shortName}
                  <strong>{money(scenario.lostSales)}</strong>
                </span>
              ))}
            </>
          }
        />
        <KpiCard
          label="Average Inventory Held"
          value={
            <>
              {result.averageInventory} <small>units</small>
            </>
          }
          tone="amber"
          badge={
            result.id === "conservative" && (
              <StatusBadge tone="amber">Near shelf capacity</StatusBadge>
            )
          }
          detail={
            <>
              {peers.map((scenario) => (
                <span key={scenario.id}>
                  {scenario.shortName}
                  <strong>{scenario.averageInventory} units</strong>
                </span>
              ))}
            </>
          }
        />
        <KpiCard
          label="Shelf Utilization"
          value={`${result.shelfUtilization}%`}
          tone="blue"
          detail={
            <>
              {peers.map((scenario) => (
                <span key={scenario.id}>
                  {scenario.shortName}
                  <strong>{scenario.shelfUtilization}%</strong>
                </span>
              ))}
            </>
          }
        />
      </div>

      <div className="scenario-charts-grid">
        <SectionCard
          title="Comparative Policy Profile"
          subtitle="Service level and shelf utilization across the saved alternatives."
          action={<span className="text-muted">Scale: 0–100%</span>}
        >
          <ChartExplorer
            data={comparisonData}
            series={scenarios.map((scenario) => ({
              key: scenario.shortName,
              label: scenario.shortName,
              color: scenario.color,
              unit: "%",
            }))}
            title="Scenario comparison"
            pointLabel="Metric"
            initialIndex={0}
            exportName="scenario-comparison-values.csv"
          >
            {(inspection) => (
              <ChartFrame
                label="Grouped bar chart comparing service level and shelf utilization for baseline, scenario A and scenario B"
                height={300}
              >
                <BarChart
                  data={comparisonData}
                  onClick={inspection.onChartClick}
                  margin={{ top: 20, right: 12, bottom: 8, left: -18 }}
                  barGap={6}
                >
                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    stroke="#e5eaf3"
                  />
                  <XAxis
                    dataKey="label"
                    tickLine={false}
                    axisLine={false}
                    tick={{ fill: "#59687e", fontSize: 12 }}
                    dy={10}
                  />
                  <YAxis
                    domain={[0, 100]}
                    tickLine={false}
                    axisLine={false}
                    tick={{ fill: "#7b8495", fontSize: 11 }}
                    unit="%"
                  />
                  <Tooltip
                    contentStyle={chartTooltipStyle}
                    formatter={(value) => `${value}%`}
                  />
                  <ReferenceLine
                    x={inspection.selectedLabel}
                    stroke="#a3bce9"
                    strokeDasharray="3 3"
                  />
                  {scenarios.map((scenario) => (
                    <Bar
                      key={scenario.id}
                      dataKey={scenario.shortName}
                      hide={!inspection.isVisible(scenario.shortName)}
                      fill={scenario.color}
                      radius={[3, 3, 0, 0]}
                      maxBarSize={42}
                      isAnimationActive={false}
                    />
                  ))}
                </BarChart>
              </ChartFrame>
            )}
          </ChartExplorer>
          <div className="info-strip">
            <strong>Comparison note:</strong> {result.note}
          </div>
        </SectionCard>
        <SectionCard
          title={
            <>
              <Box size={17} /> Shelf Capacity Risk
            </>
          }
          subtitle={`Saved capacity view · ${result.shortName}`}
          action={<StatusBadge>450 units</StatusBadge>}
        >
          <div className="scenario-capacity-list">
            {result.capacity.map((row) => (
              <div key={row.name}>
                <div className="scenario-capacity-heading">
                  <strong>{row.name}</strong>
                  <span className={row.warning ? "text-red" : "text-blue"}>
                    {row.percent}%
                  </span>
                </div>
                <div
                  className="scenario-capacity-track"
                  role="meter"
                  aria-label={`${row.name} shelf capacity used`}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={row.percent}
                >
                  <span
                    style={{
                      width: `${row.percent}%`,
                      background: row.warning ? "#c92d35" : "#0755d7",
                    }}
                  />
                </div>
                <p className="text-muted">{row.occupied}</p>
              </div>
            ))}
          </div>
          <div className="info-strip scenario-risk-note">
            <TriangleAlert size={17} />
            <span>
              {result.id === "conservative"
                ? "Upper-shelf capacity is tight in this saved scenario. Review the assortment before comparing alternatives."
                : "Shelf headroom varies across the saved alternatives. Capacity allocation remains part of the comparison."}
            </span>
          </div>
        </SectionCard>
      </div>

      <SectionCard
        title={
          <>
            <SlidersHorizontal size={18} /> Experiment History
          </>
        }
        subtitle="Load a saved experiment to inspect its configuration and results."
      >
        <div className="table-scroll">
          <table className="data-table scenario-history">
            <thead>
              <tr>
                <th>Scenario</th>
                <th>Created</th>
                <th>Key Parameters</th>
                <th>Service Level</th>
                <th>Lost Sales</th>
                <th>Shelf Util.</th>
                <th>Status</th>
                <th>
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {[scenarios[1], scenarios[2], scenarios[0]].map((scenario) => (
                <tr
                  key={scenario.id}
                  className={
                    result.id === scenario.id ? "scenario-selected-row" : ""
                  }
                >
                  <td>
                    <span className="scenario-history-name">
                      <i style={{ background: scenario.color }} />
                      {scenario.name}
                    </span>
                  </td>
                  <td>{scenario.created}</td>
                  <td>
                    {scenario.configuration.reorderPoint}; S:{" "}
                    {scenario.configuration.targetStock}; LT:{" "}
                    {scenario.configuration.leadTime}
                  </td>
                  <td>
                    <strong
                      className={
                        scenario.serviceLevel >= 95 ? "text-green" : ""
                      }
                    >
                      {scenario.serviceLevel}%
                    </strong>
                  </td>
                  <td>{money(scenario.lostSales)}</td>
                  <td>{scenario.shelfUtilization}%</td>
                  <td>
                    <StatusBadge
                      tone={scenario.id === "baseline" ? "neutral" : "green"}
                    >
                      {scenario.id === "baseline" ? "Benchmark" : "Saved"}
                    </StatusBadge>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      aria-label={`View ${scenario.name}`}
                      onClick={() => loadPreset(scenario, true, true)}
                    >
                      {result.id === scenario.id ? "Viewing" : "View Result"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
      <p className="scenario-footer">
        <CircleHelp size={14} /> Saved comparison · 26 catalog products ·
        October 2024
      </p>
    </div>
  );
}
