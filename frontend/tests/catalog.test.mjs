import test from "node:test";
import assert from "node:assert/strict";
import { products } from "../src/data/mock/products.ts";
import { emptyCatalogFilters, queryCatalog } from "../src/utils/catalog.ts";

test("catalog combines category, status and text without changing the source catalog", () => {
  const original = products.map((product) => product.id);
  const result = queryCatalog(
    products,
    { search: "MINERAL", category: "Beverages", status: "Critical" },
    { key: "catalog", direction: "asc" },
  );
  assert.deepEqual(
    result.map((product) => product.id),
    ["P-167"],
  );
  assert.deepEqual(
    products.map((product) => product.id),
    original,
  );
});

test("catalog numeric sorting supports both directions and leaves source order intact", () => {
  const ascending = queryCatalog(products, emptyCatalogFilters, {
    key: "stock",
    direction: "asc",
  });
  const descending = queryCatalog(products, emptyCatalogFilters, {
    key: "demand",
    direction: "desc",
  });
  assert.equal(ascending[0].id, "P-167");
  assert.equal(descending[0].id, "P-082");
  assert.equal(products[0].id, "P-014");
});

test("catalog searches SKU identifiers and safely returns no matches", () => {
  assert.equal(
    queryCatalog(
      products,
      { ...emptyCatalogFilters, search: "sku-p-014" },
      { key: "name", direction: "asc" },
    )[0].id,
    "P-014",
  );
  assert.deepEqual(
    queryCatalog(
      products,
      { ...emptyCatalogFilters, search: "does not exist" },
      { key: "price", direction: "desc" },
    ),
    [],
  );
});
