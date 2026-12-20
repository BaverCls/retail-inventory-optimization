import test from "node:test";
import assert from "node:assert/strict";
import { answerChart } from "../src/utils/analystPresentation.ts";
import { axisLimits, linePath, niceLimit, trailingMean, weekTicks } from "../src/utils/chart.ts";
import { weekdayNames } from "../src/utils/planPresentation.ts";
import { annualChange, leadingProducts, sortProducts, weekAfter, weekPosition } from "../src/utils/retailPresentation.ts";

const year = (first, count, units) => Array.from({ length: count }, (_, i) => ({
  week_start: weekAfter(first, i), units_sold: units, revenue: String(units), slot_observations: 10, empty_on_arrival_count: 1,
}));

test("chart limits contain every value and lines break at missing weeks", () => {
  assert.equal(niceLimit(0), 1);
  assert.equal(niceLimit(101), 150);
  assert.deepEqual(axisLimits([[1, null, 7.2]]), [0, 8]);
  assert.deepEqual(axisLimits([[-0.4, 3]]), [-0.4, 3]);
  assert.equal(linePath([0, 10, null, 5], [0, 10]), "M0.0 300.0L333.3 0.0M1000.0 150.0h4");
  assert.deepEqual(trailingMean([1, 3, null, 5], 2), [null, 2, null, 5]);
});

test("long periods are labelled by year and short ones by week", () => {
  const weeks = Array.from({ length: 70 }, (_, i) => weekAfter("2007-12-03", i));
  assert.deepEqual(weekTicks(weeks).map(({ index }) => weeks[index]), ["2007-12-03", "2008-01-07", "2009-01-05"]);
  assert.deepEqual(weekTicks(weeks.slice(0, 13)).map(({ index }) => index), [0, 4, 8, 12]);
  assert.deepEqual(weekTicks(["2009-01-05"]), [{ index: 0, year: false }]);
  assert.equal(weekPosition("2007-12-03", "2007-12-20T05:00:00"), 17 / 7);
});

test("the yearly headline needs two full consecutive years", () => {
  const before = year("2007-01-01", 52, 100), after = year("2008-01-07", 52, 60);
  assert.deepEqual(annualChange([...before, ...after], "units"), { year: "2008", previous: 100, current: 60 });
  assert.deepEqual(annualChange([...before, ...after], "empty"), { year: "2008", previous: 0.1, current: 0.1 });
  assert.equal(annualChange(after, "units"), null);
  assert.equal(annualChange([...before, ...after.slice(0, 20)], "units"), null);
});

test("products are ranked by profit and sorted by the chosen column", () => {
  const product = (name, gross_profit, empty) =>
    ({ name, sales: { gross_profit, units_sold: 1, slot_observations: 10, empty_on_arrival_count: empty } });
  const list = [product("Çay", "10", 1), product("Cips", "60", 3), product("Su", "30", 0)];
  const { ranked, count, emptyPart } = leadingProducts(list);
  assert.deepEqual(ranked.map(({ name }) => name), ["Cips", "Su", "Çay"]);
  assert.equal(count, 1);
  assert.equal(emptyPart, 0.75);
  assert.deepEqual(sortProducts(list, "name", false, "tr").map(({ name }) => name), ["Cips", "Çay", "Su"]);
  assert.deepEqual(sortProducts(list, "empty", true, "tr").map(({ name }) => name), ["Cips", "Çay", "Su"]);
  assert.equal(leadingProducts([]).count, 0);
});

test("visit days are written as a range only when consecutive", () => {
  assert.equal(weekdayNames([0, 3], "en"), "Monday, Thursday");
  assert.equal(weekdayNames([0, 1, 2, 3, 4], "tr"), "Pazartesi–Cuma");
});

test("analyst rows become a chart only when each row has its own label and a measure", () => {
  const format = (column, value) => value === null ? null : String(value);
  const answer = (columns, rows) => ({ status: "ok", view: "sales", columns, rows, truncated: false, explanation: null });
  const weekly = answer(["name", "target_week", "predicted_units"], [["A", "2008-11-24", 5], ["A", "2008-12-01", 6]]);
  assert.deepEqual(answerChart(weekly, format), {
    kind: "columns", measure: "predicted_units",
    items: [{ label: "2008-11-24", value: 5 }, { label: "2008-12-01", value: 6 }],
  });
  const policies = answer(["policy", "visits_per_week", "net_contribution"], [["IE-2", 1, 9], ["IE-2", 2, 8], ["operator", null, 7]]);
  assert.deepEqual(answerChart(policies, format).items.map(({ label }) => label), ["IE-2, 1", "IE-2, 2", "operator"]);
  assert.equal(answerChart(answer(["name"], [["A"], ["B"]]), format), null);
  assert.equal(answerChart(answer(["name", "dead_stock"], [["A", 1], ["B", 1]]), format), null);
  assert.equal(answerChart(answer(["name", "units_sold"], [["A", 1], ["A", 2]]), format), null);
  assert.equal(answerChart(answer(["name", "weeks_of_cover"], [["A", null], ["B", 2]]), format), null);
});
