import type { ScenarioSummary } from "../../types/scenarios";

// Predefined demo results only. Inputs are never evaluated by a simulation.
export const scenarios: ScenarioSummary[] = [
  {
    id: "baseline",
    name: "Baseline Current Policy",
    shortName: "Baseline",
    created: "Oct 28, 2024 · 09:15",
    color: "#59687e",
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
    shelfUtilization: 76,
    note: "The baseline provides a reference for the two saved policy alternatives.",
    capacity: [
      {
        name: "Upper shelf",
        occupied: "144 / 180 capacity units",
        percent: 80,
      },
      {
        name: "Middle shelf",
        occupied: "108 / 150 capacity units",
        percent: 72,
      },
      { name: "Lower shelf", occupied: "90 / 120 capacity units", percent: 75 },
    ],
  },
  {
    id: "conservative",
    name: "Scenario A: Conservative Buffer",
    shortName: "Scenario A",
    created: "Oct 31, 2024 · 14:20",
    color: "#0755d7",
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
    shelfUtilization: 92.8,
    note: "Scenario A has the highest service level in this saved comparison, with more inventory held and less shelf headroom.",
    capacity: [
      {
        name: "Upper shelf",
        occupied: "174 / 180 capacity units",
        percent: 96.7,
        warning: true,
      },
      {
        name: "Middle shelf",
        occupied: "134 / 150 capacity units",
        percent: 89.3,
      },
      {
        name: "Lower shelf",
        occupied: "110 / 120 capacity units",
        percent: 91.7,
      },
    ],
  },
  {
    id: "lean",
    name: "Scenario B: Lean Just-in-Time",
    shortName: "Scenario B",
    created: "Oct 31, 2024 · 11:05",
    color: "#dc8500",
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
    shelfUtilization: 54.4,
    note: "Scenario B holds less inventory in this saved comparison, alongside lower service and higher estimated lost sales.",
    capacity: [
      {
        name: "Upper shelf",
        occupied: "101 / 180 capacity units",
        percent: 56.1,
      },
      {
        name: "Middle shelf",
        occupied: "83 / 150 capacity units",
        percent: 55.3,
      },
      {
        name: "Lower shelf",
        occupied: "61 / 120 capacity units",
        percent: 50.8,
      },
    ],
  },
];

export const scenarioProfile = [
  {
    metric: "Service level",
    Baseline: 91.4,
    "Scenario A": 97.2,
    "Scenario B": 86.8,
  },
  {
    metric: "Shelf utilization",
    Baseline: 76,
    "Scenario A": 92.8,
    "Scenario B": 54.4,
  },
];

export const scenarioOptions = {
  assortment: ["Current 18 products", "Top 18 products", "Top 16 products"],
  reorderPoint: ["Baseline level", "+20% buffer", "−15% buffer"],
  targetStock: ["400 units", "428 units", "320 units"],
  leadTime: ["2 days", "3 days"],
  period: ["30 days", "60 days", "90 days"],
};
