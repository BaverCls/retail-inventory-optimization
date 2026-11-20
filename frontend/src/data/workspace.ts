import { analystQuestions } from "./mock/aiAnalyst.ts";
import { forecastSnapshots } from "./mock/forecast.ts";
import { overviewComparison, reportingContext } from "./mock/overview.ts";
import { assortmentBenchmark, assortmentCandidates } from "./mock/planning.ts";
import { products } from "./mock/products.ts";
import { scenarios } from "./mock/scenarios.ts";
import type { AnalystResult } from "../types/analyst.ts";
import type { AssortmentResult } from "../types/planning.ts";
import type { ScenarioConfiguration } from "../types/scenarios.ts";
import type { InventoryStatus, Product } from "../types/viewModels.ts";
import { money } from "../utils/format.ts";
import {
  findAnalystFixture,
  findScenarioFixture,
} from "../utils/mockSelection.ts";

const catalog = {
  products,
  categories: [...new Set(products.map((product) => product.category))],
  statuses: ["Healthy", "Low Stock", "Empty"] as InventoryStatus[],
  stock: products.reduce((total, product) => total + product.stock, 0),
  capacity: products.reduce((total, product) => total + product.capacity, 0),
};

export const salesRevenue = (product: Product) =>
  product.unitsSold * product.price;

export const grossProfit = (product: Product) =>
  Math.round(product.unitsSold * (product.price - product.unitCost) * 100) /
  100;

export function getCatalog() {
  return catalog;
}

export function getReportingContext() {
  return reportingContext;
}

export function getOverview() {
  return {
    unitsSold: products.reduce(
      (total, product) => total + product.unitsSold,
      0,
    ),
    revenue: products.reduce(
      (total, product) => total + salesRevenue(product),
      0,
    ),
    profit: products.reduce(
      (total, product) => total + grossProfit(product),
      0,
    ),
    ...overviewComparison,
    weeklySales: products[0].weeklyDemand.map((_, index) => ({
      label: `Week ${index + 1}`,
      units: products.reduce(
        (total, product) => total + product.weeklyDemand[index],
        0,
      ),
    })),
    topProducts: [...products]
      .sort((left, right) => right.unitsSold - left.unitsSold)
      .slice(0, 5),
    availability: catalog.statuses.map((status) => ({
      status,
      count: products.filter((product) => product.status === status).length,
    })),
    stock: catalog.stock,
    capacity: catalog.capacity,
    productCount: products.length,
    reorderCount: products.filter((product) => product.recommendedOrder > 0)
      .length,
  };
}

export function getForecasts() {
  return forecastSnapshots.map((snapshot) => ({
    ...snapshot,
    product: products.find((product) => product.id === snapshot.productId)!,
  }));
}

export function getAssortment() {
  const results = assortmentCandidates.map(
    ([
      id,
      expectedContribution,
      requiredCapacity,
      selected,
    ]): AssortmentResult => ({
      product: products.find((product) => product.id === id)!,
      expectedContribution,
      requiredCapacity,
      selected,
    }),
  );
  const selected = results.filter((result) => result.selected);
  const capacityUsed = selected.reduce(
    (sum, result) => sum + result.requiredCapacity,
    0,
  );
  const objective = selected.reduce(
    (sum, result) => sum + result.expectedContribution,
    0,
  );

  return {
    results,
    selectedCount: selected.length,
    capacityUsed,
    capacityLimit: assortmentBenchmark.capacityLimit,
    objective,
    comparison: [
      { name: "Greedy", ...assortmentBenchmark.greedy },
      {
        name: "Dynamic Programming",
        objective,
        capacityUsed,
        ...assortmentBenchmark.dynamicProgramming,
      },
    ],
  };
}

export function getReplenishment() {
  return [...products].sort(
    (left, right) => right.recommendedOrder - left.recommendedOrder,
  );
}

export function getScenarios() {
  return scenarios;
}

export function getScenarioResult(configuration: ScenarioConfiguration) {
  return findScenarioFixture(scenarios, configuration);
}

export function getAnalystQuestions() {
  return Object.values(analystQuestions);
}

export function getAnalystResult(question: string): AnalystResult | undefined {
  const match = findAnalystFixture(
    Object.entries(analystQuestions).map(([id, question]) => ({
      id,
      question,
    })),
    question,
  );
  if (!match) return undefined;

  if (match.id === "profit") {
    const leaders = [...products]
      .sort((left, right) => grossProfit(right) - grossProfit(left))
      .slice(0, 5);
    return {
      id: "profit",
      question: match.question,
      title: "Gross Profit by Product",
      summary: `${leaders[0].name} led gross profit at ${money(grossProfit(leaders[0]))} in the saved reporting period.`,
      columns: ["Units Sold", "Revenue", "Gross Profit"],
      rows: leaders.map((product) => ({
        product,
        values: [
          product.unitsSold,
          money(salesRevenue(product)),
          money(grossProfit(product)),
        ],
      })),
    };
  }

  if (match.id === "forecast") {
    const leaders = [...products]
      .sort((left, right) => right.demand - left.demand)
      .slice(0, 5);
    return {
      id: "forecast",
      question: match.question,
      title: "Highest Forecast Demand",
      summary: `${leaders[0].name} has the highest saved seven-day forecast at ${leaders[0].demand} units.`,
      columns: ["Current Stock", "7-Day Forecast"],
      rows: leaders.map((product) => ({
        product,
        values: [product.stock, product.demand],
      })),
    };
  }

  if (match.id === "assortment") {
    const excluded = getAssortment().results.filter(
      (result) => !result.selected,
    );
    return {
      id: "assortment",
      question: match.question,
      title: "Products Outside the Optimized Assortment",
      summary: `${excluded.length} products were excluded from the saved capacity-constrained assortment.`,
      columns: ["Contribution", "Required Capacity"],
      rows: excluded.map(
        ({ product, expectedContribution, requiredCapacity }) => ({
          product,
          values: [money(expectedContribution), `${requiredCapacity} units`],
        }),
      ),
    };
  }

  const pending = getReplenishment().filter(
    (product) => product.recommendedOrder > 0,
  );
  return {
    id: "replenishment",
    question: match.question,
    title: "Replenishment Priority",
    summary: `${pending.length} products have a saved replenishment recommendation. ${pending[0].name} is empty and has the largest recommended quantity at ${pending[0].recommendedOrder} units.`,
    columns: [
      "Current Stock",
      "Reorder Point (s)",
      "Target Level (S)",
      "Recommended Qty",
      "Status",
    ],
    rows: pending.map((product) => ({
      product,
      values: [
        product.stock,
        product.reorderPoint,
        product.targetStock,
        `+${product.recommendedOrder}`,
        product.status,
      ],
    })),
  };
}
