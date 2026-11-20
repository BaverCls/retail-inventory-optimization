// Frontend presentation models. The backend response schema is defined separately.
export type Tone = "blue" | "green" | "amber" | "red" | "neutral";
export type InventoryStatus = "Healthy" | "Low Stock" | "Empty";

export interface Product {
  id: string;
  sku: string;
  name: string;
  category: string;
  unitsSold: number;
  price: number;
  unitCost: number;
  stock: number;
  capacity: number;
  status: InventoryStatus;
  weeklyDemand: number[];
  demand: number;
  reorderPoint: number;
  targetStock: number;
  recommendedOrder: number;
}
