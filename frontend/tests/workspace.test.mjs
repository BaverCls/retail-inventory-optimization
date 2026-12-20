import test from "node:test";
import assert from "node:assert/strict";
import { createWorkspace } from "../src/data/workspace.ts";
import { filterProducts, forecastChart, preferredForecastTotal, salesTimeline } from "../src/utils/retailPresentation.ts";
import { makeFormatters } from "../src/utils/format.ts";

const { decimal, ratio } = makeFormatters("en");

function mockApi(t, handler) {
  return t.mock.method(globalThis, "fetch", async (input, options) => {
    assert.equal(options.headers.Accept, "application/json");
    assert.ok(options.signal instanceof AbortSignal);
    return handler(new URL(input, "http://frontend.test"));
  });
}

const signal = new AbortController().signal;

test("overview and weekly sales come from the configured API and retain nulls and recorded zeros", async (t) => {
  const observed = { pos_id: 9561, first_visit_at: null, empty_on_arrival_rate: null, sales: { units_sold: 3921 } };
  const weekly = [{ week_start: "2009-01-05", units_sold: 0 }, { week_start: "2009-01-19", units_sold: 125 }];
  mockApi(t, (url) => {
    assert.equal(url.origin, "http://fastapi.test");
    assert.ok(url.pathname.startsWith("/retail/api/v1/overview"));
    return Response.json(url.pathname.endsWith("weekly-sales") ? weekly : observed);
  });
  const workspace = createWorkspace("http://fastapi.test/retail/");
  assert.deepEqual(await workspace.overview(signal), observed);
  const timeline = salesTimeline(await workspace.weeklySales(signal));
  assert.deepEqual(timeline.map(({ week, record }) => [week, record?.units_sold ?? null]), [
    ["2009-01-05", 0], ["2009-01-12", null], ["2009-01-19", 125],
  ]);
});

test("catalog loads once with its totals and filters by name, manufacturer and final-visit presence", async (t) => {
  const catalog = [
    { product_id: 81, name: "Snack", category: "Bars", manufacturer: "Acme", present_at_latest_machine_visit: true },
    { product_id: 18, name: "Second snack", category: "Bars", present_at_latest_machine_visit: false },
  ];
  const fetch = mockApi(t, (url) => {
    assert.equal(url.pathname, "/api/v1/overview/products");
    return Response.json({ weeks: ["2009-02-16"], items: catalog });
  });
  const { items: result } = await createWorkspace().productPerformance(signal);
  assert.equal(fetch.mock.callCount(), 1);
  assert.deepEqual(filterProducts(result, "acme", "", ""), [catalog[0]]);
  assert.deepEqual(filterProducts(result, "SNACK", "bars", "historical"), [catalog[1]]);
  assert.deepEqual(filterProducts(result, "81", "", "final"), [catalog[0]]);
  assert.deepEqual(filterProducts(result, "no match", "", ""), []);
});

test("selected product loads its detail and its own weekly history, preserving missing stock", async (t) => {
  const details = { product_id: 142, latest_stock_observation: null, present_at_latest_machine_visit: false };
  const weekly = [{ week_start: "2009-02-02", units_sold: 13 }];
  mockApi(t, (url) => {
    assert.match(url.pathname, /^\/api\/v1\/products\/142(\/weekly-sales)?$/);
    return Response.json(url.pathname.endsWith("weekly-sales") ? weekly : details);
  });
  assert.deepEqual(await createWorkspace().product(142, signal), { detail: details, weekly });
});

test("forecast loads a product catalog and pins detail, holdout and future requests to the listed run", async (t) => {
  const run = { run_id: "saved-run", anchor_week: "2009-02-16", horizon_weeks: 2 };
  const detail = { product_id: 71, run, preferred_model: "holt_winters", models: [{ mape: 12.75, mase: null }] };
  const evaluation = [{ week_start: "2009-02-16", model: "holt_winters", actual_units: 0, predicted_units: 2 }];
  const future = [{ week_start: "2009-02-23", model: "holt_winters", actual_units: null, predicted_units: 1 }];
  const fetch = mockApi(t, (url) => {
    if (url.pathname === "/api/v1/forecasts") return Response.json([detail]);
    assert.match(url.pathname, /^\/api\/v1\/forecasts\/71(\/evaluation|\/future)?$/);
    assert.equal(url.searchParams.get("run_id"), "saved-run");
    if (url.pathname.endsWith("/evaluation")) return Response.json({ points: evaluation });
    if (url.pathname.endsWith("/future")) return Response.json({ points: future });
    return Response.json(detail);
  });
  const workspace = createWorkspace();
  const [saved] = await workspace.forecasts(signal);
  const result = await workspace.forecast(saved.product_id, saved.run.run_id, signal);
  assert.equal(fetch.mock.callCount(), 4);
  assert.equal(result.detail.models[0].mape, 12.75);
  assert.equal(result.detail.models[0].mase, null);
  assert.deepEqual(result.evaluation, evaluation);
  assert.deepEqual(result.future, future);
});

test("Report 4 pins the run, product and horizon and keeps fixed-origin planning independent", async (t) => {
  const prefix = "/api/v1/forecasting/report-4/runs";
  let available = false;
  const fetch = mockApi(t, (url) => {
    if (url.pathname === prefix) return Response.json(available ? [{ run_id: "report4-run" }] : []);
    if (url.pathname === prefix + "/report4-run") return Response.json({ products: [{ product_id: 155 }] });
    if (url.pathname === prefix + "/report4-run/evaluation") {
      assert.equal(url.searchParams.get("horizon"), "4");
      assert.equal(url.searchParams.get("product_id"), "155");
      return Response.json({
        points: [{ actual_units: 0, predicted_units: null, status: "failed" }],
        metrics: [{ model: "holt_winters", metrics: { paired_count: 0, failed_count: 1 } }],
        common_metrics: [],
      });
    }
    assert.equal(url.pathname, prefix + "/report4-run/products/155/planning");
    assert.equal(url.search, "");
    return available ? Response.json({ product: { assortment_input_ready: true }, values: [{ predicted_units: 0 }] })
      : Response.json({}, { status: 503 });
  });
  const workspace = createWorkspace();
  assert.deepEqual(await workspace.report4Runs(signal), []);
  await assert.rejects(workspace.report4Planning("report4-run", 155, signal), { code: "errorDatabase" });
  available = true;
  const [run] = await workspace.report4Runs(signal);
  const { products: [product] } = await workspace.report4Run(run.run_id, signal);
  const evaluation = await workspace.report4Evaluation(run.run_id, 4, product.product_id, signal);
  assert.deepEqual(evaluation.points,
    [{ actual_units: 0, predicted_units: null, status: "failed" }]);
  assert.equal(evaluation.metrics[0].metrics.failed_count, 1);
  assert.deepEqual(evaluation.common_metrics, []);
  const planning = await workspace.report4Planning(run.run_id, product.product_id, signal);
  assert.deepEqual(planning.values, [{ predicted_units: 0 }]);
  assert.equal(planning.product.assortment_input_ready, true);
  assert.equal(fetch.mock.callCount(), 6);
});

test("forecast chart preserves actual zeros and gaps and omits failed-model forecasts", () => {
  const detail = {
    preferred_model: "holt_winters",
    run: { anchor_week: "2009-02-09", horizon_weeks: 2 },
    models: [
      { model: "holt_winters", evaluation_status: "ok", future_status: "ok" },
      { model: "gradient_boosting", evaluation_status: "failed", future_status: "failed" },
    ],
  };
  const chart = forecastChart(detail, [
    { model: "holt_winters", week_start: "2009-02-02", actual_units: 0, predicted_units: 1.5 },
  ], [
    { model: "gradient_boosting", week_start: "2009-02-16", actual_units: null, predicted_units: 99 },
    { model: "holt_winters", week_start: "2009-02-23", actual_units: null, predicted_units: 11 },
  ]);
  assert.deepEqual(chart.map(({ actual }) => actual), [0, null, null, null]);
  assert.deepEqual(chart.map(({ holt_winters_evaluation }) => holt_winters_evaluation), [1.5, null, null, null]);
  assert.deepEqual(chart.map(({ gradient_boosting_future }) => gradient_boosting_future), [null, null, null, null]);
  assert.deepEqual(chart.map(({ holt_winters_future }) => holt_winters_future), [null, null, null, 11]);
  assert.equal(preferredForecastTotal(detail, chart), null);
  chart[2].holt_winters_future = 0;
  assert.equal(preferredForecastTotal(detail, chart), 11);
  assert.equal(preferredForecastTotal({ ...detail, preferred_model: null }, chart), null);
});

test("optimization keeps API provenance, separate selections and precise non-monetary objectives", async (t) => {
  const summary = { run_id: "live-selected-run", approval_status: "provisional", relative_objective_gap: null };
  const detail = {
    ...summary, provenance: { total_capacity: { kind: "assumed" } },
    results: [
      { algorithm: "greedy", objective_value: "1234567890123.123456", selected_product_ids: [17] },
      { algorithm: "dynamic_programming", objective_value: "1234567890124.123456", selected_product_ids: [16, 18] },
    ],
  };
  mockApi(t, (url) => {
    if (url.pathname === "/api/v1/optimization/runs") return Response.json({ items: [summary] });
    assert.equal(url.pathname, "/api/v1/optimization/runs/live-selected-run");
    return Response.json(detail);
  });
  const workspace = createWorkspace();
  const page = await workspace.optimizationRuns(signal);
  const result = await workspace.optimizationRun(page.items[0].run_id, signal);
  assert.deepEqual(result, detail);
  assert.equal(result.approval_status, "provisional");
  assert.equal(decimal(result.results[1].objective_value), "1,234,567,890,124.123456");
  assert.equal(ratio(result.relative_objective_gap), "Unavailable");
  assert.equal(ratio(0), "0%");
});

test("503 and missing-product responses reach the caller without substituting fixtures", async (t) => {
  mockApi(t, (url) => url.pathname.includes("/products/")
    ? new Response(null, { status: 404 })
    : new Response(null, { status: 503 }));
  const workspace = createWorkspace();
  await assert.rejects(workspace.overview(signal), { status: 503, code: "errorDatabase" });
  await assert.rejects(workspace.product(33, signal), { status: 404, code: "errorNotFound" });
  await assert.rejects(workspace.optimizationRuns(signal), { status: 503 });
});

test("offline requests reject and successful empty results remain empty", async (t) => {
  mockApi(t, (url) => {
    if (url.pathname.endsWith("/forecasts")) throw new TypeError("Failed to fetch");
    return Response.json({ weeks: [], page: 1, page_size: 100, total: 0, items: [] });
  });
  const workspace = createWorkspace();
  await assert.rejects(workspace.forecasts(signal), { code: "errorNetwork" });
  assert.deepEqual((await workspace.productPerformance(signal)).items, []);
  assert.deepEqual((await workspace.optimizationRuns(signal)).items, []);
});
