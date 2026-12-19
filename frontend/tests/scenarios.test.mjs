import test from "node:test";
import assert from "node:assert/strict";
import { createWorkspace } from "../src/data/workspace.ts";
import {
  baseScenarioId, kpiChartRows, kpiFormatter, scenarioGroups, scenariosInGroup, walkAwayRange,
} from "../src/utils/scenarioPresentation.ts";

const kpi = (mean, ci_low = mean, ci_high = mean, unit = "units") => ({ mean, ci_low, ci_high, unit });
const scenario = (scenario_id, group, kpis) => ({ scenario_id, group, description: scenario_id, kpis });
const scenarios = [
  scenario("A_visits_5", "A", { lost_sales: kpi(43.6, 40, 47), fill_rate: kpi(0.977, 0.976, 0.978, "share") }),
  scenario("A_visits_3", "A", { lost_sales: kpi(110, 105, 115) }),
  scenario("B_alloc_5", "B", { lost_sales: kpi(null, null, null) }),
  scenario("A_visits_5_p_low", "A (p range)", { lost_sales: kpi(23.5) }),
  scenario("A_visits_5_p_high", "A (p range)", { lost_sales: kpi(49.1) }),
];

test("groups keep file order and filter scenarios", () => {
  assert.deepEqual(scenarioGroups(scenarios), ["A", "B", "A (p range)"]);
  assert.deepEqual(scenariosInGroup(scenarios, "A").map((item) => item.scenario_id), ["A_visits_5", "A_visits_3"]);
  assert.equal(scenariosInGroup(scenarios, null).length, scenarios.length);
});

test("walk-away range is found from the base run or from a variant", () => {
  assert.equal(baseScenarioId("A_visits_5_p_high"), "A_visits_5");
  assert.equal(baseScenarioId("A_visits_5"), "A_visits_5");
  assert.deepEqual(walkAwayRange(scenarios, "A_visits_5", "lost_sales"), { low: 23.5, high: 49.1 });
  assert.deepEqual(walkAwayRange(scenarios, "A_visits_5_p_low", "lost_sales"), { low: 23.5, high: 49.1 });
  assert.equal(walkAwayRange(scenarios, "A_visits_3", "lost_sales"), null);
});

test("chart rows carry confidence distances and skip missing values", () => {
  const rows = kpiChartRows(scenarios.slice(0, 3), "lost_sales");
  assert.deepEqual(rows.map((row) => row.id), ["A_visits_5", "A_visits_3"]);
  assert.deepEqual(rows[0].error.map((value) => +value.toFixed(1)), [3.6, 3.4]);
});

test("KPI values are formatted by unit and language", () => {
  const en = kpiFormatter("en");
  const tr = kpiFormatter("tr");
  assert.equal(en(0.977, "share"), "97.7%");
  assert.equal(tr(0.977, "share"), "%97,7");
  assert.equal(en(43.59, "units"), "43.6");
  assert.equal(en(746.73, "dataset currency"), "747");
  assert.equal(en(null, "units"), null);
});

test("scenario results come from the read-only API", async (t) => {
  const paths = [];
  t.mock.method(globalThis, "fetch", async (input) => {
    paths.push(new URL(input, "http://frontend.test").pathname);
    return Response.json({ scenarios: [] });
  });
  const workspace = createWorkspace("http://fastapi.test");
  const signal = new AbortController().signal;
  await workspace.scenarios(signal);
  await workspace.scenario("A visits/5", signal);
  assert.deepEqual(paths, ["/api/v1/scenarios", "/api/v1/scenarios/A%20visits%2F5"]);
});
