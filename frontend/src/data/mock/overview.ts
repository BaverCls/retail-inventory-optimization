import type {
  OverviewSnapshot,
  InventoryHealthRow,
} from "../../types/overview";
import { products } from "./products";
// Saved demo reporting snapshots; these values do not establish business definitions.
const daily = [
  2970, 3170, 2670, 3370, 3570, 3370, 3770, 3470, 4070, 3970, 4370, 3870, 3970,
  4070, 4470, 4070, 3770, 4070, 4270, 4470, 4670, 5070, 5270, 5790, 4970, 5170,
  4870, 4670, 4370, 4170, 3630,
];
const smooth = [
  2880, 2970, 3050, 3170, 3310, 3420, 3510, 3610, 3710, 3810, 3920, 4010, 4080,
  4160, 4220, 4270, 4330, 4400, 4490, 4600, 4780, 4920, 5050, 5160, 5200, 5140,
  5030, 4870, 4650, 4440, 4210,
];
const previous = [
  2480, 2370, 2800, 2680, 3110, 2940, 3350, 3160, 3570, 3400, 3920, 3650, 3390,
  3760, 3980, 3690, 3430, 3570, 4050, 3880, 4290, 4560, 4220, 4500, 4810, 4630,
  4420, 4290, 4110, 3890, 3720,
];
export const overviewSnapshots: OverviewSnapshot[] = [
  {
    id: "month",
    label: "October 2024",
    period: "31D",
    title: "31-Day Sales Trend & Moving Average",
    sales: 128450,
    change: "+8.2%",
    average: 4144,
    peak: 5790,
    trend: daily.map((actual, index) => ({
      label: `Oct ${index + 1}`,
      actual,
      average: smooth[index],
      previous: previous[index],
    })),
  },
  {
    id: "quarter",
    label: "Q3 Benchmark",
    period: "Q3",
    title: "Q3 Weekly Sales Trend",
    sales: 362800,
    change: "+5.6%",
    average: 27908,
    peak: 34400,
    trend: [
      { label: "Jul 1", actual: 23500, average: 24000, previous: 22400 },
      { label: "Jul 8", actual: 24800, average: 24600, previous: 23000 },
      { label: "Jul 15", actual: 26300, average: 25100, previous: 24900 },
      { label: "Jul 22", actual: 25900, average: 25900, previous: 24800 },
      { label: "Jul 29", actual: 27100, average: 26500, previous: 25000 },
      { label: "Aug 5", actual: 28100, average: 27000, previous: 26800 },
      { label: "Aug 12", actual: 26900, average: 27700, previous: 26000 },
      { label: "Aug 19", actual: 29200, average: 28600, previous: 27800 },
      { label: "Aug 26", actual: 30100, average: 29400, previous: 28700 },
      { label: "Sep 2", actual: 28300, average: 30000, previous: 26800 },
      { label: "Sep 9", actual: 34400, average: 30700, previous: 32000 },
      { label: "Sep 16", actual: 28700, average: 30500, previous: 27400 },
      { label: "Sep 23", actual: 29500, average: 29700, previous: 28200 },
    ],
  },
  {
    id: "year",
    label: "Year-to-Date",
    period: "YTD",
    title: "Year-to-Date Monthly Sales Trend",
    sales: 1185650,
    change: "+11.4%",
    average: 118565,
    peak: 134500,
    trend: [
      { label: "Jan", actual: 98500, average: 101000, previous: 90600 },
      { label: "Feb", actual: 102400, average: 103000, previous: 94500 },
      { label: "Mar", actual: 110800, average: 108000, previous: 102000 },
      { label: "Apr", actual: 115600, average: 113000, previous: 105000 },
      { label: "May", actual: 120500, average: 119000, previous: 109000 },
      { label: "Jun", actual: 124600, average: 124000, previous: 112000 },
      { label: "Jul", actual: 119600, average: 126000, previous: 108000 },
      { label: "Aug", actual: 130700, average: 129000, previous: 118000 },
      { label: "Sep", actual: 134500, average: 131000, previous: 123000 },
      { label: "Oct", actual: 128450, average: 130000, previous: 118700 },
    ],
  },
];
export const inventoryHealth: InventoryHealthRow[] = [
  {
    label: "Healthy Stock",
    status: "Healthy",
    count: 18,
    percentage: 69.2,
    tone: "green",
    color: "#16a255",
  },
  {
    label: "Low Stock Caution",
    status: "Low Stock",
    count: 5,
    percentage: 19.2,
    tone: "amber",
    color: "#e18b05",
  },
  {
    label: "Critical Stock",
    status: "Critical",
    count: 2,
    percentage: 7.7,
    tone: "red",
    color: "#d3313d",
  },
  {
    label: "Excess / Stagnant",
    status: "Excess",
    count: 1,
    percentage: 3.9,
    tone: "neutral",
    color: "#78869b",
  },
];
export const overviewPriority = [
  "P-014",
  "P-082",
  "P-167",
  "P-105",
  "P-033",
].map((id) => products.find((product) => product.id === id)!);
export const overviewTopProducts = [
  { product: products[0], revenue: 18420, share: "14.3%" },
  { product: products[1], revenue: 14890, share: "11.6%" },
  { product: products[3], revenue: 11200, share: "8.7%" },
  { product: products[2], revenue: 9640, share: "7.5%" },
  { product: products[6], revenue: 8110, share: "6.3%" },
];
export const overviewForecast = [
  { label: "Oct 25", demand: 31, forecast: null },
  { label: "Oct 26", demand: 35, forecast: null },
  { label: "Oct 27", demand: 28, forecast: null },
  { label: "Oct 28", demand: 39, forecast: null },
  { label: "Oct 29", demand: 42, forecast: null },
  { label: "Oct 30", demand: 34, forecast: null },
  { label: "Oct 31", demand: 43, forecast: null },
  { label: "Nov 1", demand: null, forecast: 40 },
  { label: "Nov 2", demand: null, forecast: 44 },
  { label: "Nov 3", demand: null, forecast: 47 },
  { label: "Nov 4", demand: null, forecast: 46 },
  { label: "Nov 5", demand: null, forecast: 49 },
  { label: "Nov 6", demand: null, forecast: 48 },
  { label: "Nov 7", demand: null, forecast: 52 },
];
