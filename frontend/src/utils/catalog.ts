import type { Product } from "../types/viewModels";

export interface CatalogFilters {
  search: string;
  category: string;
  status: string;
}
export type CatalogSortKey = "catalog" | "name" | "stock" | "demand" | "price";
export interface CatalogSort {
  key: CatalogSortKey;
  direction: "asc" | "desc";
}
export const emptyCatalogFilters: CatalogFilters = {
  search: "",
  category: "All Categories",
  status: "All Statuses",
};

// Display filtering/sorting only; no inventory classification or analytical values are computed.
export function queryCatalog(
  products: readonly Product[],
  filters: CatalogFilters,
  sort: CatalogSort,
) {
  const query = filters.search.trim().toLowerCase();
  const filtered = products.filter(
    (product) =>
      `${product.name} ${product.id} ${product.sku} ${product.category}`
        .toLowerCase()
        .includes(query) &&
      (filters.category === "All Categories" ||
        product.category === filters.category) &&
      (filters.status === "All Statuses" || product.status === filters.status),
  );
  if (sort.key === "catalog") return filtered;
  const key = sort.key;
  const direction = sort.direction === "asc" ? 1 : -1;
  return filtered.sort(
    (left, right) =>
      direction *
      (key === "name"
        ? left.name.localeCompare(right.name, "en")
        : left[key] - right[key]),
  );
}
