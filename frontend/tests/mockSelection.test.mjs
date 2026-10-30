import test from "node:test";
import assert from "node:assert/strict";
import { scenarios } from "../src/data/mock/scenarios.ts";
import {
  findAnalystFixture,
  findScenarioFixture,
  scenarioConfigurationsMatch,
} from "../src/utils/mockSelection.ts";

test("all authored scenario configurations resolve to their own result fixture", () => {
  for (const scenario of scenarios) {
    assert.equal(
      findScenarioFixture(scenarios, { ...scenario.configuration }),
      scenario,
    );
  }
});

test("changing any scenario parameter rejects a saved result rather than simulating it", () => {
  const original = scenarios[1].configuration;
  for (const key of Object.keys(original)) {
    const changed = { ...original, [key]: "unavailable parameter value" };
    assert.equal(findScenarioFixture(scenarios, changed), undefined);
    assert.equal(scenarioConfigurationsMatch(original, changed), false);
  }
  assert.equal(scenarios[1].configuration, original);
});

test("analyst accepts punctuation and casing differences on an authored question", () => {
  const saved = {
    question: "Which products are most at risk of stockout?",
    id: "stockout",
  };
  assert.equal(
    findAnalystFixture(
      [saved],
      "  WHICH PRODUCTS ARE MOST AT RISK OF STOCKOUT!  ",
    ),
    saved,
  );
});

test("unknown or partial analyst questions do not reuse a prior answer", () => {
  const saved = {
    question: "Which products are most at risk of stockout?",
    id: "stockout",
  };
  assert.equal(findAnalystFixture([saved], "stockout"), undefined);
  assert.equal(
    findAnalystFixture([saved], "How many people visited today?"),
    undefined,
  );
  assert.equal(findAnalystFixture([saved], ""), undefined);
});
