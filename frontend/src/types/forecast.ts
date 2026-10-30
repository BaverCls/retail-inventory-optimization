// Presentation models for the forecast prototype, not IE-1 integration contracts.
export type ForecastHorizon = 7 | 14 | 30;
export interface ForecastSnapshot {
  productId: string;
  productName: string;
  category: string;
  historical: number[];
  // Explicit demo values: estimate, lower bound, upper bound. No model runs here.
  future: [number, number, number][];
  metrics: Record<
    ForecastHorizon,
    {
      total: number;
      prior: number;
      average: string;
      peak: number;
      change: string;
    }
  >;
  mape: string;
  mase: string;
  comparisonMape: string;
  comparisonMase: string;
}
