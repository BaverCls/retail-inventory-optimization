// Presentation model for a saved forecast, separate from IE-1 integration contracts.
export type ForecastHorizon = 7 | 14 | 30;
export interface ForecastSnapshot {
  productId: string;
  historical: number[];
  // Fixed example values: estimate, lower bound, upper bound.
  future: [number, number, number][];
  mape: string;
  mase: string;
  comparisonMape: string;
  comparisonMase: string;
}
