import type { ChartPoint, InventoryStatus, Tone } from "./viewModels";
export interface OverviewSnapshot {
  id: string;
  label: string;
  period: string;
  title: string;
  sales: number;
  change: string;
  average: number;
  peak: number;
  trend: ChartPoint[];
}
export interface InventoryHealthRow {
  label: string;
  status: InventoryStatus;
  count: number;
  percentage: number;
  tone: Tone;
  color: string;
}
