import { apiClient } from "../api/client.ts";
import type {
  CatalogProduct, ForecastDetail, ForecastSeries, ForecastSummary,
  OptimizationDetail, OptimizationRun, Overview, Page, ProductDetail,
  ProductWeeklySales, ScenarioDetail, ScenarioSet, WeeklySales,
} from "../api/types.ts";

export function createWorkspace(baseUrl?: string) {
  const get = apiClient(baseUrl);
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
  };
}

export const workspace = createWorkspace();
