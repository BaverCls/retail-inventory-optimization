import type { Product, Tone } from "./viewModels";

// Replaceable screen data, not a CENG-2 LLM/Text-to-SQL response contract.
export type AnalystView = "stockout" | "forecast" | "sales" | "lostSales";
export interface AnalystResult {
  id: AnalystView;
  question: string;
  title: string;
  summary: string;
  observations: { productId: string; text: string }[];
  products: Product[];
  metrics: { label: string; value: string; detail: string; tone: Tone }[];
  tableTitle: string;
  chartTitle: string;
  chartSubtitle: string;
  chartKey: "daysSupply" | "demand" | "contribution" | "lostSales";
  chartUnit: string;
}
