import type {
  ScenarioConfiguration,
  ScenarioSummary,
} from "../types/scenarios";

// Select authored fixtures only. These helpers never generate analytical results.
export function findAnalystFixture<T extends { question: string }>(
  fixtures: T[],
  question: string,
): T | undefined {
  return fixtures.find(
    (fixture) =>
      normalizeQuestion(fixture.question) === normalizeQuestion(question),
  );
}

export function normalizeQuestion(question: string): string {
  return question
    .trim()
    .toLowerCase()
    .replace(/[?.!]+$/, "");
}

export function scenarioConfigurationsMatch(
  first: ScenarioConfiguration,
  second: ScenarioConfiguration,
): boolean {
  return (
    first.assortment === second.assortment &&
    first.reorderPoint === second.reorderPoint &&
    first.targetStock === second.targetStock &&
    first.leadTime === second.leadTime &&
    first.period === second.period
  );
}

export function findScenarioFixture(
  fixtures: ScenarioSummary[],
  configuration: ScenarioConfiguration,
): ScenarioSummary | undefined {
  return fixtures.find((fixture) =>
    scenarioConfigurationsMatch(fixture.configuration, configuration),
  );
}
