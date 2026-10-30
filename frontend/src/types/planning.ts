import type { Product, Tone } from "./viewModels";

// Presentation models only; these do not define an IE-1 output contract.
export interface AssortmentResult {
  product: Product;
  selected: boolean;
  expectedContribution: number;
  capacityShare: string;
  status: string;
  tone: Tone;
}
export interface ReplenishmentRecommendation {
  product: Product;
  priority: "High" | "Medium" | "Low" | "None";
  note: string;
}
