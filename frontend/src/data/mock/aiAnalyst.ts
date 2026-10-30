import type { AnalystResult } from "../../types/analyst";
import { products } from "./products";

// All answers are authored demo fixtures. No LLM, SQL, or analytical calculation.
const selectProducts = (...ids: string[]) =>
  ids.map((id) => products.find((product) => product.id === id)!);

export const analystResults: AnalystResult[] = [
  {
    id: "stockout",
    question: "Which products are most at risk of stockout?",
    title: "Inventory Stockout Risk",
    summary:
      "Three products in this saved view have fewer than two days of supply. Organic Roast Coffee has the highest estimated lost-sales exposure. Review the replenishment recommendations alongside each product’s lead time.",
    observations: [
      {
        productId: "P-014",
        text: "8 units in stock · 1.6 days of supply · suggested order: 28 units.",
      },
      {
        productId: "P-082",
        text: "12 units in stock · 1.9 days of supply · suggested order: 35 units.",
      },
      {
        productId: "P-167",
        text: "6 units in stock · 1.4 days of supply · suggested order: 29 units.",
      },
    ],
    products: selectProducts("P-014", "P-082", "P-167", "P-105"),
    metrics: [
      {
        label: "Priority Lost-Sales Exposure",
        value: "₺9,740",
        detail: "Across the three priority products",
        tone: "red",
      },
      {
        label: "Products to Review",
        value: "3 products",
        detail: "Fewer than 2 days of supply",
        tone: "blue",
      },
      {
        label: "Suggested Priority Volume",
        value: "92 units",
        detail: "Saved replenishment recommendations",
        tone: "blue",
      },
    ],
    tableTitle: "Supporting Inventory Data",
    chartTitle: "Days of Supply by Product",
    chartSubtitle:
      "Compare the saved supply estimates before reviewing product-specific lead times.",
    chartKey: "daysSupply",
    chartUnit: "days",
  },
  {
    id: "forecast",
    question: "Which products have the highest forecast demand?",
    title: "Highest Forecast Demand",
    summary:
      "Artisan Sourdough Loaf leads the saved seven-day forecast at 45 units, followed by Almond Milk and Organic Roast Coffee. Two of these products are marked for replenishment review in the catalog.",
    observations: [
      {
        productId: "P-082",
        text: "45 units of demand in the saved 7-day forecast · current stock: 12 units.",
      },
      {
        productId: "P-033",
        text: "38 units of demand in the saved 7-day forecast · healthy stock.",
      },
      {
        productId: "P-014",
        text: "34 units of demand in the saved 7-day forecast · critical stock.",
      },
    ],
    products: selectProducts("P-082", "P-033", "P-014", "P-073", "P-009"),
    metrics: [
      {
        label: "Highest Forecast",
        value: "45 units",
        detail: "Artisan Sourdough Loaf",
        tone: "blue",
      },
      {
        label: "Forecast Horizon",
        value: "7 days",
        detail: "Nov 1–7, 2024",
        tone: "blue",
      },
      {
        label: "Products in This View",
        value: "5 products",
        detail: "Selected high-demand products",
        tone: "green",
      },
    ],
    tableTitle: "Supporting Forecast Data",
    chartTitle: "Saved 7-Day Demand Forecast",
    chartSubtitle: "Predefined demand values for the five selected products.",
    chartKey: "demand",
    chartUnit: "units",
  },
  {
    id: "sales",
    question: "Which products contribute most to sales?",
    title: "Top Sales Contributors",
    summary:
      "Organic Roast Coffee and Artisan Sourdough Loaf are the largest sales contributors in this saved period. Coffee also carries a critical stock flag, so its contribution can be reviewed together with the inventory view.",
    observations: [
      {
        productId: "P-014",
        text: "₺18,420 contribution · critical stock at 8 units.",
      },
      {
        productId: "P-082",
        text: "₺14,890 contribution · low stock at 12 units.",
      },
      {
        productId: "P-009",
        text: "₺11,200 contribution · healthy stock at 35 units.",
      },
    ],
    products: selectProducts("P-014", "P-082", "P-009", "P-105", "P-044"),
    metrics: [
      {
        label: "Leading Product",
        value: "₺18,420",
        detail: "Organic Roast Coffee 250g",
        tone: "blue",
      },
      {
        label: "Reporting Period",
        value: "31 days",
        detail: "Oct 1–31, 2024",
        tone: "blue",
      },
      {
        label: "Top Products Shown",
        value: "5 products",
        detail: "Ranked by saved sales contribution",
        tone: "green",
      },
    ],
    tableTitle: "Supporting Sales Data",
    chartTitle: "Product Sales Contribution",
    chartSubtitle: "Contribution in the saved October reporting period.",
    chartKey: "contribution",
    chartUnit: "₺",
  },
  {
    id: "lostSales",
    question: "Which products show potential lost sales?",
    title: "Potential Lost-Sales Exposure",
    summary:
      "Organic Roast Coffee has the largest potential lost-sales value in this saved view, followed by Artisan Sourdough Loaf and Sparkling Mineral Water. Review these products alongside their demand and replenishment recommendations.",
    observations: [
      {
        productId: "P-014",
        text: "₺5,220 estimated lost sales · 8 units currently in stock.",
      },
      {
        productId: "P-082",
        text: "₺2,925 estimated lost sales · 12 units currently in stock.",
      },
      {
        productId: "P-167",
        text: "₺1,595 estimated lost sales · 6 units currently in stock.",
      },
    ],
    products: selectProducts("P-014", "P-082", "P-167", "P-105"),
    metrics: [
      {
        label: "Largest Exposure",
        value: "₺5,220",
        detail: "Organic Roast Coffee 250g",
        tone: "red",
      },
      {
        label: "Selected Exposure",
        value: "₺10,532",
        detail: "Across the four products shown",
        tone: "amber",
      },
      {
        label: "Products in This View",
        value: "4 products",
        detail: "Saved potential lost-sales values",
        tone: "blue",
      },
    ],
    tableTitle: "Supporting Lost-Sales Data",
    chartTitle: "Potential Lost Sales by Product",
    chartSubtitle: "Estimated exposure across the selected products.",
    chartKey: "lostSales",
    chartUnit: "₺",
  },
];

export const suggestedQuestions = analystResults.map(({ id, question }) => ({
  id,
  question,
}));
