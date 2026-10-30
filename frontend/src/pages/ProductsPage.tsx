import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Archive,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ArrowRight,
  Boxes,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Download,
  PackageCheck,
  RotateCcw,
  Search,
  TriangleAlert,
  TrendingUp,
} from "lucide-react";
import { Bar, BarChart, Cell, ReferenceLine, Tooltip, XAxis } from "recharts";
import { ChartExplorer } from "../components/charts/ChartExplorer";
import { ChartFrame, chartTooltipStyle } from "../components/charts/ChartFrame";
import {
  InventoryBadge,
  ProductGlyph,
  ProductLabel,
  inventoryTone,
} from "../components/common/ProductLabel";
import {
  EmptyState,
  KpiCard,
  Notice,
  PageHeader,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import { productCategories, products } from "../data/mock/products";
import { forecastSnapshots } from "../data/mock/forecast";
import type { InventoryStatus, Product } from "../types/viewModels";
import { downloadCsv } from "../utils/export";
import { money } from "../utils/format";
import { queryCatalog } from "../utils/catalog";
import type {
  CatalogFilters,
  CatalogSort,
  CatalogSortKey,
} from "../utils/catalog";
import "./products.css";

const statuses: InventoryStatus[] = [
  "Healthy",
  "Low Stock",
  "Critical",
  "Excess",
];
const pageSize = 8;
const demandDays = ["Fri", "Sat", "Sun", "Mon", "Tue", "Wed", "Thu"];

function ProductInspector({ product }: { product: Product }) {
  const forecast = forecastSnapshots.find(
    (snapshot) => snapshot.productId === product.id,
  );
  const positionColor =
    product.status === "Critical"
      ? "#c12832"
      : product.status === "Low Stock"
        ? "#ba7900"
        : "#0755d7";
  const scaleMaximum = Math.max(product.stock, product.targetStock);
  const demandPoints = product.demand7.map((units, index) => ({
    label: `Oct ${25 + index} · ${demandDays[index]}`,
    units,
  }));
  return (
    <aside
      id="selected-product-details"
      className={`product-inspector inspector-${inventoryTone[product.status]}`}
      aria-label="Selected product details"
    >
      <div className="product-inspector-body">
        <div className="product-inspector-header">
          <ProductGlyph category={product.category} />
          <div>
            <div className="product-detail-tags">
              <StatusBadge>{product.id}</StatusBadge>
              <StatusBadge>{product.category}</StatusBadge>
            </div>
            <h2>{product.name}</h2>
            <p className="text-muted">{product.sku}</p>
          </div>
        </div>
        <div className="product-detail-tiles">
          <div
            className={`product-state-tile tile-${inventoryTone[product.status]}`}
          >
            <InventoryBadge status={product.status} />
            <strong>{product.stock} units</strong>
            <small>Current stock</small>
          </div>
          <div className="product-capacity-tile">
            <Boxes size={18} />
            <div>
              <span>Shelf requirement</span>
              <strong>{product.shelfRequirement} units</strong>
              <small>Capacity view</small>
            </div>
          </div>
        </div>
        <div className="product-position-panel">
          <div className="product-detail-heading">
            <h3>Inventory Position</h3>
            <span className="text-muted">Units</span>
          </div>
          <div
            className="product-position-track"
            role="img"
            aria-label={`Current stock ${product.stock}, reorder point ${product.reorderPoint}, target stock ${product.targetStock} units`}
          >
            <span
              className="product-position-fill"
              style={{
                width: `${(product.stock / scaleMaximum) * 100}%`,
                background: positionColor,
              }}
            >
              {product.stock}
            </span>
            <span
              className="product-position-marker"
              style={{
                left: `${(product.reorderPoint / scaleMaximum) * 100}%`,
              }}
              title={`Reorder point ${product.reorderPoint}`}
            />
            <span
              className="product-position-target"
              style={{
                left: `${Math.min((product.targetStock / scaleMaximum) * 100, 99)}%`,
              }}
              title={`Target stock ${product.targetStock}`}
            />
          </div>
          <dl className="product-position-values">
            <div>
              <dt>Current</dt>
              <dd style={{ color: positionColor }}>{product.stock}</dd>
            </div>
            <div>
              <dt>Reorder (s)</dt>
              <dd>{product.reorderPoint}</dd>
            </div>
            <div>
              <dt>Target (S)</dt>
              <dd>{product.targetStock}</dd>
            </div>
          </dl>
        </div>
        <div className="product-demand-panel">
          <div className="product-detail-heading">
            <h3>7-Day Demand</h3>
            <span className="text-muted">{product.demand} units total</span>
          </div>
          <ChartExplorer
            key={product.id}
            data={demandPoints}
            series={[
              {
                key: "units",
                label: "Demand",
                color: "#0755d7",
                unit: "units",
              },
            ]}
            title="Product demand"
            pointLabel="Day"
            exportName={`demand-${product.id}.csv`}
          >
            {({ selectedIndex, selectedLabel, onChartClick }) => (
              <ChartFrame
                height={125}
                label={`Seven-day demand for ${product.name}`}
              >
                <BarChart
                  data={demandPoints}
                  onClick={onChartClick}
                  accessibilityLayer
                  margin={{ top: 10, right: 0, bottom: 0, left: 0 }}
                >
                  <XAxis
                    dataKey="label"
                    tickFormatter={(label) => String(label).split(" · ")[1]}
                    axisLine={false}
                    tickLine={false}
                    tick={{ fontSize: 9 }}
                  />
                  <Tooltip
                    contentStyle={chartTooltipStyle}
                    formatter={(value) => [`${value} units`, "Demand"]}
                    cursor={{ fill: "#edf3ff" }}
                  />
                  <Bar
                    dataKey="units"
                    name="Demand"
                    radius={[3, 3, 0, 0]}
                    isAnimationActive={false}
                  >
                    {product.demand7.map((_, index) => (
                      <Cell
                        key={index}
                        fill={index === selectedIndex ? "#0755d7" : "#cbdcff"}
                      />
                    ))}
                  </Bar>
                  <ReferenceLine
                    x={selectedLabel}
                    stroke="#0755d7"
                    strokeDasharray="3 3"
                  />
                </BarChart>
              </ChartFrame>
            )}
          </ChartExplorer>
          {forecast ? (
            <div className="product-forecast-caption">
              <TrendingUp size={14} />
              <span>
                Next 7 days:{" "}
                <strong>{forecast.metrics[7].total} units forecast</strong>
              </span>
            </div>
          ) : (
            <p className="product-forecast-unavailable text-muted">
              No saved forecast is available for this product.
            </p>
          )}
          <Link className="inline-link" to={`/forecast?product=${product.id}`}>
            <TrendingUp size={14} /> View product forecast{" "}
            <ArrowRight size={13} />
          </Link>
        </div>
        <div className="product-recommendation">
          <div className="product-detail-heading">
            <h3>Replenishment Recommendation</h3>
            <StatusBadge
              tone={
                product.recommendedOrder
                  ? inventoryTone[product.status]
                  : "green"
              }
            >
              {product.recommendedOrder ? "Review" : "No order"}
            </StatusBadge>
          </div>
          <div className="product-order-value">
            <span>Recommended order</span>
            <strong>{product.recommendedOrder} units</strong>
          </div>
          <p className="text-muted">
            Review the stock levels and recommendation in the planning
            workspace.
          </p>
          <Link
            className="btn btn-primary"
            to={`/planning?product=${product.id}`}
          >
            <PackageCheck size={15} /> View Replenishment Recommendations
          </Link>
        </div>
        <div className="product-bottom-metrics">
          <div>
            <span>Lead time</span>
            <strong>
              {product.leadTime} {product.leadTime === 1 ? "day" : "days"}
            </strong>
          </div>
          <div>
            <span>Unit price</span>
            <strong>{money(product.price)}</strong>
          </div>
          <div>
            <span>Recent demand</span>
            <strong>{product.demand} / 7d</strong>
          </div>
        </div>
      </div>
      <Link
        className="product-shelf-link"
        to={`/planning?product=${product.id}`}
      >
        <Boxes size={21} />
        <span>
          <strong>Assortment & Shelf Capacity</strong>
          <small>Review capacity allocation</small>
        </span>
        <ArrowRight size={15} />
      </Link>
    </aside>
  );
}

export function ProductsPage() {
  const [params, setParams] = useSearchParams();
  const [notice, setNotice] = useState("");
  const requestedCategory = params.get("category") ?? "All Categories";
  const requestedStatus = params.get("status") ?? "All Statuses";
  const filters: CatalogFilters = {
    search: params.get("q") ?? "",
    category: productCategories.includes(requestedCategory)
      ? requestedCategory
      : "All Categories",
    status: statuses.some((status) => status === requestedStatus)
      ? requestedStatus
      : "All Statuses",
  };
  const requestedSort = params.get("sort") ?? "catalog";
  const sort: CatalogSort = {
    key:
      (["catalog", "name", "stock", "demand", "price"] as const).find(
        (key) => key === requestedSort,
      ) ?? "catalog",
    direction: params.get("direction") === "desc" ? "desc" : "asc",
  };
  const filtered = queryCatalog(products, filters, sort);
  const selectedId = params.get("product");
  const selectedIndex = Math.max(
    0,
    filtered.findIndex((product) => product.id === selectedId),
  );
  const page = Math.floor(selectedIndex / pageSize) + 1;
  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
  const pageProducts = filtered.slice((page - 1) * pageSize, page * pageSize);
  const selected =
    pageProducts.find((product) => product.id === selectedId) ??
    pageProducts[0];
  const healthyCount = products.filter(
    (product) => product.status === "Healthy",
  ).length;
  const lowCount = products.filter(
    (product) => product.status === "Low Stock",
  ).length;
  const criticalCount = products.filter(
    (product) => product.status === "Critical",
  ).length;
  const excessCount = products.filter(
    (product) => product.status === "Excess",
  ).length;

  function selectProduct(id?: string) {
    const nextParams = new URLSearchParams(params);
    if (id) nextParams.set("product", id);
    else nextParams.delete("product");
    setParams(nextParams, { replace: true });
  }

  function updateFilters(next: CatalogFilters) {
    const nextParams = new URLSearchParams(params);
    for (const [key, value, defaultValue] of [
      ["q", next.search, ""],
      ["category", next.category, "All Categories"],
      ["status", next.status, "All Statuses"],
    ]) {
      if (value !== defaultValue) nextParams.set(key, value);
      else nextParams.delete(key);
    }
    const matches = queryCatalog(products, next, sort);
    const selection =
      matches.find((product) => product.id === selectedId) ?? matches[0];
    if (selection) nextParams.set("product", selection.id);
    else nextParams.delete("product");
    setParams(nextParams, { replace: true });
    setNotice("");
  }

  function changeSort(key: Exclude<CatalogSortKey, "catalog">) {
    const nextSort: CatalogSort = {
      key,
      direction:
        sort.key === key
          ? sort.direction === "asc"
            ? "desc"
            : "asc"
          : key === "demand"
            ? "desc"
            : "asc",
    };
    const nextParams = new URLSearchParams(params);
    nextParams.set("sort", key);
    nextParams.set("direction", nextSort.direction);
    const first = queryCatalog(products, filters, nextSort)[0];
    if (first) nextParams.set("product", first.id);
    setParams(nextParams, { replace: true });
  }

  function sortHeader(key: Exclude<CatalogSortKey, "catalog">, label: string) {
    const Icon =
      sort.key !== key
        ? ArrowUpDown
        : sort.direction === "asc"
          ? ArrowUp
          : ArrowDown;
    return (
      <button
        type="button"
        className="catalog-sort-button"
        onClick={() => changeSort(key)}
        aria-label={`Sort by ${label}${sort.key === key ? `, currently ${sort.direction === "asc" ? "ascending" : "descending"}` : ""}`}
      >
        {label}
        <Icon size={12} aria-hidden="true" />
      </button>
    );
  }

  function resetFilters() {
    const nextParams = new URLSearchParams(params);
    for (const key of ["q", "category", "status", "sort", "direction"])
      nextParams.delete(key);
    nextParams.set("product", products[0].id);
    setParams(nextParams, { replace: true });
    setNotice("");
  }

  function exportProducts() {
    downloadCsv(
      "demo-product-catalog.csv",
      [
        "Product ID",
        "SKU",
        "Product",
        "Category",
        "Current Stock",
        "Recent Demand (7d)",
        "Unit Price (TRY)",
        "Status",
      ],
      filtered.map((product) => [
        product.id,
        product.sku,
        product.name,
        product.category,
        product.stock,
        product.demand,
        product.price,
        product.status,
      ]),
    );
    setNotice(`${filtered.length} filtered products exported as CSV.`);
  }

  return (
    <div className="products-page">
      <PageHeader
        eyebrow="INVENTORY OPERATIONS / PRODUCT HEALTH"
        title="Products & Inventory"
        description="Review product-level sales, inventory positions, stock health, and replenishment recommendations."
        actions={
          <StatusBadge tone="blue">
            Catalog scope: {products.length} products
          </StatusBadge>
        }
      />
      <div className="products-kpi-grid">
        <KpiCard
          label="Total Products"
          value={products.length}
          icon={<Archive size={18} />}
          tone="neutral"
          detail="100% active"
        />
        <KpiCard
          label="Healthy Stock"
          value={healthyCount}
          icon={<CheckCircle2 size={18} />}
          tone="green"
          detail={`${((healthyCount / products.length) * 100).toFixed(1)}% of catalog`}
        />
        <KpiCard
          label="Low Stock Warning"
          value={lowCount}
          icon={<TriangleAlert size={18} />}
          tone="amber"
          detail={`${((lowCount / products.length) * 100).toFixed(1)}% of catalog`}
        />
        <KpiCard
          label="Critical Stock"
          value={<span className="text-red">{criticalCount}</span>}
          icon={<TriangleAlert size={18} />}
          tone="red"
          detail={`${((criticalCount / products.length) * 100).toFixed(1)}% of catalog`}
        />
        <KpiCard
          label="Excess Inventory"
          value={excessCount}
          icon={<PackageCheck size={18} />}
          detail={`${((excessCount / products.length) * 100).toFixed(1)}% of catalog`}
        />
      </div>
      <SectionCard className="products-filter-card">
        <div className="products-filter-bar">
          <label className="products-search">
            <Search size={16} />
            <span className="sr-only">
              Search product name, SKU, or category
            </span>
            <input
              type="search"
              placeholder="Search product name or SKU…"
              value={filters.search}
              onChange={(event) =>
                updateFilters({ ...filters, search: event.target.value })
              }
            />
          </label>
          <label className="field">
            <span className="sr-only">Category</span>
            <select
              value={filters.category}
              onChange={(event) =>
                updateFilters({ ...filters, category: event.target.value })
              }
            >
              <option>All Categories</option>
              {productCategories.map((category) => (
                <option key={category}>{category}</option>
              ))}
            </select>
          </label>
          <label className="field">
            <span className="sr-only">Stock status</span>
            <select
              value={filters.status}
              onChange={(event) =>
                updateFilters({ ...filters, status: event.target.value })
              }
            >
              <option>All Statuses</option>
              {statuses.map((status) => (
                <option key={status}>{status}</option>
              ))}
            </select>
          </label>
          <button className="btn btn-secondary" onClick={resetFilters}>
            <RotateCcw size={14} />
            Reset
          </button>
          <button
            className="btn btn-secondary"
            onClick={exportProducts}
            disabled={filtered.length === 0}
          >
            <Download size={14} />
            Export CSV
          </button>
        </div>
      </SectionCard>
      {notice && <Notice>{notice}</Notice>}
      <div
        className={`products-workspace ${selected ? "" : "products-workspace-empty"}`}
      >
        <SectionCard className="products-catalog-card no-padding">
          <div className="products-catalog-heading">
            <h2>
              Store Catalog{" "}
              <StatusBadge>{filtered.length} Products</StatusBadge>
            </h2>
            <span>
              {sort.key === "catalog"
                ? "Select a product · Click headings to sort"
                : `Sorted by ${sort.key === "demand" ? "recent demand" : sort.key === "stock" ? "current stock" : sort.key === "price" ? "unit price" : "product name"} · ${sort.direction === "asc" ? "ascending" : "descending"}`}
            </span>
          </div>
          <div className="table-scroll">
            <table className="data-table products-table">
              <thead>
                <tr>
                  <th
                    aria-sort={
                      sort.key === "name"
                        ? sort.direction === "asc"
                          ? "ascending"
                          : "descending"
                        : "none"
                    }
                  >
                    {sortHeader("name", "Product & SKU")}
                  </th>
                  <th>Category</th>
                  <th
                    className="numeric"
                    aria-sort={
                      sort.key === "stock"
                        ? sort.direction === "asc"
                          ? "ascending"
                          : "descending"
                        : "none"
                    }
                  >
                    {sortHeader("stock", "Current Stock")}
                  </th>
                  <th
                    className="numeric"
                    aria-sort={
                      sort.key === "demand"
                        ? sort.direction === "asc"
                          ? "ascending"
                          : "descending"
                        : "none"
                    }
                  >
                    {sortHeader("demand", "Recent Demand (7d)")}
                  </th>
                  <th
                    className="numeric"
                    aria-sort={
                      sort.key === "price"
                        ? sort.direction === "asc"
                          ? "ascending"
                          : "descending"
                        : "none"
                    }
                  >
                    {sortHeader("price", "Unit Price")}
                  </th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {pageProducts.map((product) => (
                  <tr
                    key={product.id}
                    className={`selectable ${selected?.id === product.id ? "selected" : ""}`}
                    onClick={() => selectProduct(product.id)}
                  >
                    <td>
                      <button
                        className="products-row-button"
                        type="button"
                        aria-pressed={selected?.id === product.id}
                        aria-controls="selected-product-details"
                        onClick={(event) => {
                          event.stopPropagation();
                          selectProduct(product.id);
                        }}
                      >
                        <ProductLabel product={product} />
                      </button>
                    </td>
                    <td>
                      <StatusBadge>{product.category}</StatusBadge>
                    </td>
                    <td
                      className={`numeric ${product.status === "Critical" ? "text-red" : product.status === "Healthy" ? "text-green" : ""}`}
                    >
                      <strong>{product.stock}</strong> units
                    </td>
                    <td className="numeric">{product.demand} units</td>
                    <td className="numeric">{money(product.price)}</td>
                    <td>
                      <InventoryBadge status={product.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {filtered.length === 0 ? (
            <EmptyState>
              No products match your filters. Adjust the search or reset the
              filters.
            </EmptyState>
          ) : (
            <div className="section-footer products-table-footer">
              <span>
                Showing{" "}
                <strong>
                  {(page - 1) * pageSize + 1}–
                  {Math.min(page * pageSize, filtered.length)}
                </strong>{" "}
                of <strong>{filtered.length}</strong> products
              </span>
              <nav
                className="products-pagination"
                aria-label="Catalog pagination"
              >
                <button
                  className="icon-button"
                  aria-label="Previous page"
                  disabled={page === 1}
                  onClick={() =>
                    selectProduct(filtered[(page - 2) * pageSize]?.id)
                  }
                >
                  <ChevronLeft size={15} />
                </button>
                {Array.from({ length: pageCount }, (_, index) => index + 1).map(
                  (value) => (
                    <button
                      key={value}
                      className={value === page ? "active" : ""}
                      aria-label={`Page ${value}`}
                      aria-current={value === page ? "page" : undefined}
                      onClick={() =>
                        selectProduct(filtered[(value - 1) * pageSize]?.id)
                      }
                    >
                      {value}
                    </button>
                  ),
                )}
                <button
                  className="icon-button"
                  aria-label="Next page"
                  disabled={page === pageCount}
                  onClick={() => selectProduct(filtered[page * pageSize]?.id)}
                >
                  <ChevronRight size={15} />
                </button>
              </nav>
            </div>
          )}
        </SectionCard>
        {selected && <ProductInspector product={selected} />}
      </div>
    </div>
  );
}
