import type {
  AssortmentResult,
  ReplenishmentRecommendation,
} from "../../types/planning";
import { products } from "./products";

// Explicit frontend demo outputs. No optimization or inventory policy is calculated.
export const planningSummary = {
  selectedProducts: 18,
  totalProducts: 26,
  shelfUsed: 410,
  shelfCapacity: 450,
  expectedContribution: 48250,
  expectedContributionChange: "+12.4%",
  expectedCoverage: "9.4 Days",
  snapshot: "Oct 31, 2024",
};
export const capacitySegments = [
  { label: "Coffee & Tea", units: 110, color: "#0755d7" },
  { label: "Bakery", units: 85, color: "#4080e9" },
  { label: "Beverages", units: 75, color: "#59687e" },
  { label: "Dairy & Alt", units: 55, color: "#63958a" },
  { label: "Snacks & Pantry", units: 85, color: "#148149" },
  { label: "Available", units: 40, color: "#d5e3ff" },
];
// The selected IDs and contributions are fixed examples, not selection rules.
const selectedAssortment: Record<string, number> = {
  "P-014": 8200,
  "P-082": 6900,
  "P-009": 5200,
  "P-105": 4500,
  "P-190": 4200,
  "P-167": 3800,
  "P-025": 3000,
  "P-051": 2600,
  "P-062": 2200,
  "P-201": 1800,
  "P-219": 1500,
  "P-112": 1200,
  "P-123": 900,
  "P-134": 800,
  "P-145": 600,
  "P-156": 500,
  "P-178": 300,
  "P-212": 50,
};
export const featuredAssortmentIds = [
  "P-014",
  "P-082",
  "P-009",
  "P-105",
  "P-188",
  "P-204",
];
export const assortmentResults: AssortmentResult[] = products.map(
  (product) => ({
    product,
    selected: product.id in selectedAssortment,
    expectedContribution:
      selectedAssortment[product.id] ?? product.contribution,
    capacityShare:
      product.id in selectedAssortment
        ? `${((product.shelfRequirement / 450) * 100).toFixed(1)}%`
        : "0.0%",
    status:
      (
        {
          "P-014": "Revenue anchor",
          "P-082": "High velocity",
          "P-009": "High contribution",
          "P-105": "Stable demand",
        } as Record<string, string>
      )[product.id] ??
      (product.id in selectedAssortment ? "Selected" : "Outside assortment"),
    tone:
      product.id in selectedAssortment
        ? product.id === "P-082"
          ? "green"
          : "blue"
        : "neutral",
  }),
);
const recommendationRows: [
  string,
  ReplenishmentRecommendation["priority"],
  string,
][] = [
  ["P-014", "High", "Priority replenishment in the current planning snapshot."],
  ["P-082", "High", "Priority replenishment in the current planning snapshot."],
  ["P-167", "High", "Priority replenishment in the current planning snapshot."],
  ["P-105", "Medium", "Review replenishment at the next planning cycle."],
  ["P-009", "Low", "Monitor inventory against the displayed policy levels."],
  ["P-033", "None", "No replenishment is recommended in this snapshot."],
];
export const replenishmentRecommendations: ReplenishmentRecommendation[] =
  recommendationRows.flatMap(([id, priority, note]) => {
    const product = products.find((item) => item.id === id);
    return product ? [{ product, priority, note }] : [];
  });
