import test from "node:test";
import assert from "node:assert/strict";
import {
  getAnalystQuestions,
  getAnalystResult,
  getAssortment,
  getCatalog,
  getForecasts,
  getOverview,
  getReplenishment,
} from "../src/data/workspace.ts";

test("overview totals and forecast fixtures agree with the catalog", () => {
  const overview = getOverview();
  const { products } = getCatalog();
  assert.equal(products.length, 26);
  assert.equal(new Set(products.map(({ id }) => id)).size, products.length);
  assert.equal(
    overview.weeklySales.reduce((sum, week) => sum + week.units, 0),
    overview.unitsSold,
  );
  assert.equal(
    overview.availability.reduce((sum, row) => sum + row.count, 0),
    products.length,
  );
  assert.ok(
    products.every(({ stock, capacity }) => stock >= 0 && stock <= capacity),
  );
  for (const { product, future } of getForecasts()) {
    assert.equal(future.length, 30);
    assert.equal(
      future.slice(0, 7).reduce((sum, [value]) => sum + value, 0),
      product.demand,
    );
  }
});

test("saved analyst answers reflect the displayed planning outputs", () => {
  const questions = getAnalystQuestions();
  assert.equal(questions.length, 4);
  const answers = questions.map(getAnalystResult);
  assert.ok(answers.every((answer) => answer.rows.length > 0));
  const assortment = getAssortment();
  assert.ok(assortment.capacityUsed <= assortment.capacityLimit);
  assert.deepEqual(
    answers
      .find(({ id }) => id === "assortment")
      .rows.map(({ product }) => product.id),
    assortment.results
      .filter(({ selected }) => !selected)
      .map(({ product }) => product.id),
  );
  assert.deepEqual(
    answers
      .find(({ id }) => id === "replenishment")
      .rows.map(({ product }) => product.id),
    getReplenishment()
      .filter(({ recommendedOrder }) => recommendedOrder > 0)
      .map(({ id }) => id),
  );
  assert.equal(getAnalystResult("Give me a different analysis"), undefined);
});
