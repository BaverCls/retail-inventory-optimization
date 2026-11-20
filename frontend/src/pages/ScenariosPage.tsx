import { useState } from "react";
import { Archive, Package, Percent } from "lucide-react";
import { KpiCard, Notice, SectionCard } from "../components/common/Ui";
import { getScenarioResult, getScenarios } from "../data/workspace";
import type { ScenarioConfiguration } from "../types/scenarios";
import { money } from "../utils/format";

const fields = [
  { key: "assortment", label: "Assortment" },
  { key: "reorderPoint", label: "Reorder Point (s)" },
  { key: "targetStock", label: "Target Stock (S)" },
] as const;

export function ScenariosPage() {
  const scenarios = getScenarios();
  const [preset, setPreset] = useState(scenarios[0].id);
  const [configuration, setConfiguration] = useState<ScenarioConfiguration>(
    scenarios[0].configuration,
  );
  const [result, setResult] = useState(scenarios[0]);
  const [message, setMessage] = useState("");

  function selectPreset(id: string) {
    const scenario = scenarios.find((item) => item.id === id)!;
    setPreset(scenario.id);
    setConfiguration(scenario.configuration);
    setResult(scenario);
    setMessage("");
  }

  function showResult() {
    const match = getScenarioResult(configuration);
    if (!match) {
      setMessage(
        "No saved scenario matches these settings. Choose a preset or adjust the fields.",
      );
      return;
    }
    selectPreset(match.id);
    setMessage(`Viewing ${match.shortName}.`);
  }

  return (
    <>
      <SectionCard
        title="Scenario Configuration"
        subtitle="Explore saved comparisons for predefined assortment and stock settings."
      >
        <form
          className="scenario-form"
          onSubmit={(event) => {
            event.preventDefault();
            showResult();
          }}
        >
          <label className="field">
            <span>Scenario preset</span>
            <select
              value={preset}
              onChange={(event) => selectPreset(event.target.value)}
            >
              {!preset && (
                <option value="" disabled>
                  Custom selection
                </option>
              )}
              {scenarios.map(({ id, shortName }) => (
                <option key={id} value={id}>
                  {shortName}
                </option>
              ))}
            </select>
          </label>
          {fields.map(({ key, label }) => (
            <label className="field" key={key}>
              <span>{label}</span>
              <select
                value={configuration[key]}
                onChange={(event) => {
                  setConfiguration({
                    ...configuration,
                    [key]: event.target.value,
                  });
                  setPreset("");
                  setMessage("");
                }}
              >
                {[
                  ...new Set(scenarios.map((item) => item.configuration[key])),
                ].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </label>
          ))}
          <button type="submit" className="btn btn-primary">
            View Saved Result
          </button>
        </form>
        {message ? (
          <Notice>{message}</Notice>
        ) : (
          !preset && (
            <Notice>
              The results below still show the saved {result.shortName} preset.
            </Notice>
          )
        )}
      </SectionCard>
      <SectionCard title={result.name} subtitle={result.note}>
        <div className="kpi-grid three-kpis scenario-metrics">
          <KpiCard
            label="Lost Sales"
            value={money(result.lostSales)}
            icon={<Archive />}
          />
          <KpiCard
            label="Average Inventory"
            value={result.averageInventory}
            detail="units"
            icon={<Package />}
          />
          <KpiCard
            label="Service Level"
            value={`${result.serviceLevel}%`}
            icon={<Percent />}
          />
        </div>
        <div className="table-scroll">
          <table className="data-table plan-table">
            <thead>
              <tr>
                <th>Saved Scenario</th>
                <th className="numeric">Lost Sales</th>
                <th className="numeric">Average Inventory</th>
                <th className="numeric">Service Level</th>
              </tr>
            </thead>
            <tbody>
              {scenarios.map((scenario) => (
                <tr
                  key={scenario.id}
                  className={scenario.id === result.id ? "selected" : undefined}
                >
                  <td>
                    <button
                      className="scenario-select"
                      type="button"
                      onClick={() => selectPreset(scenario.id)}
                      aria-pressed={scenario.id === result.id}
                    >
                      {scenario.shortName}
                    </button>
                  </td>
                  <td className="numeric">{money(scenario.lostSales)}</td>
                  <td className="numeric">{scenario.averageInventory} units</td>
                  <td className="numeric">{scenario.serviceLevel}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </>
  );
}
