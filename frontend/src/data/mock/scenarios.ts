import type { ScenarioSummary } from "../../types/scenarios";

// Predefined demo results only. Inputs are never evaluated by a simulation.
export const scenarios: ScenarioSummary[] = [
  {
    id: "baseline",
    name: "Baseline Current Policy",
    shortName: "Baseline",
    configuration: {
      assortment: "Current 18 products",
      reorderPoint: "Baseline level",
      targetStock: "400 units",
      leadTime: "2 days",
      period: "60 days",
    },
    serviceLevel: 91.4,
    lostSales: 8420,
    averageInventory: 342,
    note: "The baseline provides a reference for the two saved policy alternatives.",
  },
  {
    id: "conservative",
    name: "Scenario A: Conservative Buffer",
    shortName: "Scenario A",
    configuration: {
      assortment: "Top 18 products",
      reorderPoint: "+20% buffer",
      targetStock: "428 units",
      leadTime: "2 days",
      period: "60 days",
    },
    serviceLevel: 97.2,
    lostSales: 2150,
    averageInventory: 418,
    note: "Scenario A has the highest service level in this saved comparison, with more inventory held and less shelf headroom.",
  },
  {
    id: "lean",
    name: "Scenario B: Lean Just-in-Time",
    shortName: "Scenario B",
    configuration: {
      assortment: "Top 16 products",
      reorderPoint: "−15% buffer",
      targetStock: "320 units",
      leadTime: "2 days",
      period: "60 days",
    },
    serviceLevel: 86.8,
    lostSales: 14800,
    averageInventory: 245,
    note: "Scenario B holds less inventory in this saved comparison, alongside lower service and higher estimated lost sales.",
  },
];
