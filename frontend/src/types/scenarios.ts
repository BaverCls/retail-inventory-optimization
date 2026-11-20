// Optional scenario presentation fixtures.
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
  configuration: ScenarioConfiguration;
  serviceLevel: number;
  lostSales: number;
  averageInventory: number;
  note: string;
}
