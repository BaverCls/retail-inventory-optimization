// Optional scenario presentation fixtures; any experiment contract needs team reconfirmation.
export interface ScenarioConfiguration {
  assortment: string;
  reorderPoint: string;
  targetStock: string;
  leadTime: string;
  period: string;
}

export interface ScenarioSummary {
  id: string;
  name: string;
  shortName: string;
  created: string;
  color: string;
  configuration: ScenarioConfiguration;
  serviceLevel: number;
  lostSales: number;
  averageInventory: number;
  shelfUtilization: number;
  note: string;
  capacity: {
    name: string;
    occupied: string;
    percent: number;
    warning?: boolean;
  }[];
}
