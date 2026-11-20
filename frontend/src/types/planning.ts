import type { Product } from "./viewModels";

// Presentation-only results for the saved knapsack comparison.
export interface AssortmentResult {
  product: Product;
  selected: boolean;
  expectedContribution: number;
  requiredCapacity: number;
}
