import {
  ChevronLeft,
  ChevronRight,
  Download,
  Search,
  Store,
} from "lucide-react";
import { useSearchParams } from "react-router-dom";
import {
  InventoryBadge,
  ProductLabel,
} from "../components/common/ProductLabel";
import {
  EmptyState,
  PageHeader,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import { getCatalog, grossProfit, salesRevenue } from "../data/workspace";
import type { Product } from "../types/viewModels";
import { emptyCatalogFilters, queryCatalog } from "../utils/catalog";
import { downloadCsv } from "../utils/export";
import { money, number } from "../utils/format";

const pageSize = 8;

function ProductDetails({ product }: { product: Product }) {
  const revenue = salesRevenue(product);
  const profit = grossProfit(product);
  const metrics = [
    { label: "Total Units Sold", value: number(product.unitsSold) },
    { label: "Revenue", value: money(revenue) },
    {
      label: "Gross Profit",
      value: money(Math.round(profit)),
      detail: `Margin ${((100 * profit) / revenue).toFixed(1)}%`,
    },
    { label: "Average Price", value: `₺${product.price.toFixed(2)}` },
  ];
  const peak = Math.max(1, ...product.weeklyDemand);
  const fill = (100 * product.stock) / product.capacity;

  return (
    <SectionCard
      className="product-detail"
      title={product.name}
      action={<InventoryBadge status={product.status} />}
    >
      <div className="product-detail-meta">
        <StatusBadge tone="blue">{product.category}</StatusBadge>{" "}
        <span>{product.id}</span>
      </div>
      <h3 className="panel-label">30-day sales performance</h3>
      <dl className="product-metrics">
        {metrics.map(({ label, value, detail }) => (
          <div className="inset" key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
            {detail && <small>{detail}</small>}
          </div>
        ))}
      </dl>
      <div className="inset product-stock">
        <h3 className="panel-label">Capacity &amp; reorder point</h3>
        <div>
          <span>
            Current Stock <strong>{product.stock} units</strong>
          </span>
          <span>
            Capacity <strong>{product.capacity} units</strong>
          </span>
        </div>
        <progress
          aria-label="Product capacity filled"
          value={product.stock}
          max={product.capacity}
        />
        <div>
          <span>Fill {fill.toFixed(0)}%</span>
          <span>
            Reorder point <strong>{product.reorderPoint}</strong>
          </span>
        </div>
      </div>
      <h3 className="panel-label">Weekly demand · Past 4 weeks</h3>
      <div className="inset weekly-demand">
        {product.weeklyDemand.map((units, index) => (
          <div key={index}>
            <span>W{index + 1}</span>
            <span className="weekly-bar" aria-hidden="true">
              <i style={{ height: `${(100 * units) / peak}%` }} />
            </span>
            <strong>{units}</strong>
          </div>
        ))}
      </div>
    </SectionCard>
  );
}

export function ProductsPage() {
  const { products, categories, statuses, stock, capacity } = getCatalog();
  const [params, setParams] = useSearchParams();
  const filters = {
    search: params.get("q") ?? "",
    category: params.get("category") ?? emptyCatalogFilters.category,
    status: params.get("status") ?? emptyCatalogFilters.status,
  };
  const results = queryCatalog(products, filters, {
    key: "catalog",
    direction: "asc",
  });
  const selectedIndex = results.findIndex(
    (product) => product.id === params.get("product"),
  );
  const pageCount = Math.max(1, Math.ceil(results.length / pageSize));
  const requestedPage = Number(params.get("page"));
  const defaultPage =
    selectedIndex < 0 ? 1 : Math.floor(selectedIndex / pageSize) + 1;
  const page =
    requestedPage > 0 && Number.isInteger(requestedPage)
      ? Math.min(requestedPage, pageCount)
      : defaultPage;
  const start = (page - 1) * pageSize;
  const visible = results.slice(start, start + pageSize);
  const selected =
    visible.find((product) => product.id === params.get("product")) ??
    visible[0];

  function setFilter(key: string, value: string, defaultValue = "") {
    const next = new URLSearchParams(params);
    if (value === defaultValue) next.delete(key);
    else next.set(key, value);
    next.delete("page");
    next.delete("product");
    setParams(next, { replace: key === "q" });
  }

  function goToPage(nextPage: number) {
    const next = new URLSearchParams(params);
    next.set("page", String(nextPage));
    next.delete("product");
    setParams(next);
  }

  function selectProduct(product: Product) {
    const next = new URLSearchParams(params);
    next.set("product", product.id);
    setParams(next);
  }

  function exportProducts() {
    downloadCsv(
      "products.csv",
      [
        "Product ID",
        "Product",
        "Category",
        "Units Sold",
        "Average Price",
        "Current Stock",
        "Capacity",
        "Status",
      ],
      results.map((product) => [
        product.id,
        product.name,
        product.category,
        product.unitsSold,
        product.price,
        product.stock,
        product.capacity,
        product.status,
      ]),
    );
  }

  return (
    <>
      <PageHeader
        title="Products & Data"
        description={`Catalog, sales performance, and stock levels for ${products.length} retail point products.`}
        actions={
          <>
            <StatusBadge tone="blue">
              <Store size={13} /> {stock} / {capacity} units placed
            </StatusBadge>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={exportProducts}
              disabled={!results.length}
            >
              <Download size={14} /> Export CSV
            </button>
          </>
        }
      />
      <SectionCard className="product-filters">
        <label className="search-control">
          <Search size={16} aria-hidden="true" />
          <span className="sr-only">Search products</span>
          <input
            className="control"
            type="search"
            placeholder="Search by product name…"
            value={filters.search}
            onChange={(event) => setFilter("q", event.target.value)}
          />
        </label>
        <select
          className="control"
          aria-label="Category"
          value={filters.category}
          onChange={(event) =>
            setFilter(
              "category",
              event.target.value,
              emptyCatalogFilters.category,
            )
          }
        >
          {[emptyCatalogFilters.category, ...categories].map((category) => (
            <option key={category}>{category}</option>
          ))}
        </select>
        <select
          className="control"
          aria-label="Status"
          value={filters.status}
          onChange={(event) =>
            setFilter("status", event.target.value, emptyCatalogFilters.status)
          }
        >
          {[emptyCatalogFilters.status, ...statuses].map((status) => (
            <option key={status}>{status}</option>
          ))}
        </select>
        <StatusBadge tone="blue" dot>
          {products.length} Products Tracked
        </StatusBadge>
      </SectionCard>
      <div className="dashboard-columns">
        <SectionCard className="no-padding product-catalog">
          {visible.length ? (
            <>
              <div className="table-scroll">
                <table
                  className="data-table catalog-table"
                  aria-label="Product catalog"
                >
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Category</th>
                      <th className="numeric">Units Sold</th>
                      <th className="numeric">Avg. Price</th>
                      <th className="numeric">Current Stock</th>
                      <th className="numeric">Capacity</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visible.map((product) => (
                      <tr
                        key={product.id}
                        className={`selectable ${product.id === selected?.id ? "selected" : ""}`}
                        onClick={() => selectProduct(product)}
                      >
                        <td>
                          <button
                            type="button"
                            className="catalog-product"
                            aria-pressed={product.id === selected?.id}
                            onClick={(event) => {
                              event.stopPropagation();
                              selectProduct(product);
                            }}
                          >
                            <ProductLabel
                              product={product}
                              secondary={`SKU: ${product.id}`}
                            />
                          </button>
                        </td>
                        <td>
                          <StatusBadge tone="neutral">
                            {product.category}
                          </StatusBadge>
                        </td>
                        <td className="numeric">{number(product.unitsSold)}</td>
                        <td className="numeric">₺{product.price.toFixed(2)}</td>
                        <td
                          className={`numeric ${product.status !== "Healthy" ? "text-red" : ""}`}
                        >
                          {product.stock}
                        </td>
                        <td className="numeric">{product.capacity}</td>
                        <td>
                          <InventoryBadge status={product.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <footer className="catalog-footer">
                <span>
                  Showing {start + 1}–{start + visible.length} of{" "}
                  {results.length} products
                </span>
                <div>
                  <button
                    type="button"
                    className="icon-button"
                    aria-label="Previous page"
                    disabled={page === 1}
                    onClick={() => goToPage(page - 1)}
                  >
                    <ChevronLeft size={15} />
                  </button>
                  <span>
                    Page {page} of {pageCount}
                  </span>
                  <button
                    type="button"
                    className="icon-button"
                    aria-label="Next page"
                    disabled={page === pageCount}
                    onClick={() => goToPage(page + 1)}
                  >
                    <ChevronRight size={15} />
                  </button>
                </div>
              </footer>
            </>
          ) : (
            <EmptyState>No products match these filters.</EmptyState>
          )}
        </SectionCard>
        {selected && <ProductDetails product={selected} />}
      </div>
    </>
  );
}
