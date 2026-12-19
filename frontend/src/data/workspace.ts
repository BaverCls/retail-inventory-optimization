import { apiClient } from "../api/client.ts";
import type { AnalystAnswer, SavedPlan } from "../api/finalPlanning.ts";
import type { Report4Detail, Report4Evaluation, Report4Horizon, Report4Planning, Report4Run } from "../api/historicalForecast.ts";
import type {
  CatalogProduct, ForecastDetail, ForecastSeries, ForecastSummary,
  OptimizationDetail, OptimizationRun, Overview, Page, ProductDetail,
  ProductWeeklySales, ScenarioDetail, ScenarioSet, WeeklySales,
} from "../api/types.ts";

export function createWorkspace(baseUrl?: string) {
  const get = apiClient(baseUrl);
  const report4 = "/forecasting/report-4/runs";
  const report4Run = (runId: string) => report4 + "/" + encodeURIComponent(runId);
  return {
    overview: (signal: AbortSignal) => get<Overview>("/overview", signal),
    weeklySales: (signal: AbortSignal) => get<WeeklySales[]>("/overview/weekly-sales", signal),
    async catalog(signal: AbortSignal) {
      const items: CatalogProduct[] = [];
      // Load the full small catalog for category and final-visit filters.
      for (let page = 1; ; page++) {
        const response = await get<Page<CatalogProduct>>("/products", signal, { page, page_size: 100 });
        items.push(...response.items);
        if (!response.items.length || items.length >= response.total) return items;
      }
    },
    async product(id: number, signal: AbortSignal) {
      const path = `/products/${id}`;
      const [detail, weekly] = await Promise.all([
        get<ProductDetail>(path, signal),
        get<ProductWeeklySales[]>(path + "/weekly-sales", signal),
      ]);
      return { detail, weekly };
    },
    forecasts: (signal: AbortSignal) => get<ForecastSummary[]>("/forecasts", signal),
    report4Runs: (signal: AbortSignal) => get<Report4Run[]>(report4, signal),
    report4Run: (runId: string, signal: AbortSignal) => get<Report4Detail>(report4Run(runId), signal),
    report4Evaluation: (runId: string, horizon: Report4Horizon, productId: number, signal: AbortSignal) =>
      get<Report4Evaluation>(report4Run(runId) + "/evaluation", signal, { horizon, product_id: productId }),
    report4Planning: (runId: string, productId: number, signal: AbortSignal) =>
      get<Report4Planning>(report4Run(runId) + "/products/" + productId + "/planning", signal),
    async forecast(productId: number, runId: string, signal: AbortSignal) {
      const path = `/forecasts/${productId}`;
      const query = { run_id: runId };
      const [detail, evaluation, future] = await Promise.all([
        get<ForecastDetail>(path, signal, query),
        get<ForecastSeries>(path + "/evaluation", signal, query),
        get<ForecastSeries>(path + "/future", signal, query),
      ]);
      return { detail, evaluation: evaluation.points, future: future.points };
    },
    optimizationRuns: (signal: AbortSignal) =>
      get<Page<OptimizationRun>>("/optimization/runs", signal, { page_size: 100 }),
    optimizationRun: (id: string, signal: AbortSignal) =>
      get<OptimizationDetail>("/optimization/runs/" + encodeURIComponent(id), signal),
    scenarios: (signal: AbortSignal) => get<ScenarioSet>("/scenarios", signal),
    scenario: (id: string, signal: AbortSignal) =>
      get<ScenarioDetail>("/scenarios/" + encodeURIComponent(id), signal),
    ie2Plan: (signal: AbortSignal) => get<SavedPlan>("/ie2/plan", signal),
    askAnalyst: (question: string, signal: AbortSignal) =>
      get<AnalystAnswer>("/analyst/query", signal, undefined, { question }),
  };
}

export const workspace = createWorkspace();
