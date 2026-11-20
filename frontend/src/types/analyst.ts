import type { Product } from "./viewModels";

export interface AnalystResult {
  id: "profit" | "forecast" | "assortment" | "replenishment";
  question: string;
  title: string;
  summary: string;
  columns: string[];
  rows: { product: Product; values: (string | number)[] }[];
}
