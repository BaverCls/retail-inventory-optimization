// Frontend-only demo view models. These are not API contracts or database fields.
export type Tone = "blue" | "green" | "amber" | "red" | "neutral";
export type InventoryStatus = "Healthy" | "Low Stock" | "Critical" | "Excess";
export interface Product {
  id: string;
  sku: string;
  name: string;
  category: string;
  stock: number;
  demand: number;
  price: number;
  status: InventoryStatus;
  demand7: number[];
  recommendedOrder: number;
  reorderPoint: number;
  targetStock: number;
  leadTime: number;
  shelfRequirement: number;
  contribution: number;
  daysSupply: number;
  lostSales: number;
}
export interface ChartPoint {
  label: string;
  [key: string]: string | number | null | [number, number];
}
