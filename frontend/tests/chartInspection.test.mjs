import test from "node:test";
import assert from "node:assert/strict";
import {
  chartPointIndex,
  formatChartValue,
  toggleChartSeries,
} from "../src/utils/chartInspection.ts";

test("blank chart space and invalid indexes never select the first point", () => {
  for (const activeTooltipIndex of [
    undefined,
    null,
    "",
    -1,
    "-1",
    "NaN",
    2.5,
    4,
  ])
    assert.equal(chartPointIndex({ activeTooltipIndex }, 4), null);
  assert.equal(chartPointIndex({ activeTooltipIndex: "0" }, 4), 0);
  assert.equal(chartPointIndex({ activeTooltipIndex: 3 }, 4), 3);
});
test("missing values stay distinct from zero and interval endpoints stay visible", () => {
  assert.equal(formatChartValue(null, { unit: "units" }), "—");
  assert.equal(formatChartValue(0, { unit: "units" }), "0 units");
  assert.equal(formatChartValue([0, 6], { unit: "units" }), "0–6 units");
  assert.equal(formatChartValue(8420, { unit: "₺" }), "₺8,420");
  assert.equal(formatChartValue(91.4, { unit: "%" }), "91.4%");
});
test("series can be isolated without leaving an empty chart", () => {
  const input = ["actual", "average"];
  assert.deepEqual(toggleChartSeries(input, "average"), ["actual"]);
  assert.deepEqual(toggleChartSeries(["actual"], "actual"), ["actual"]);
  assert.deepEqual(toggleChartSeries(["actual"], "average"), [
    "actual",
    "average",
  ]);
  assert.deepEqual(input, ["actual", "average"]);
});
