import { ChevronLeft, ChevronRight, Download, Search, Store } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import type { CatalogProduct, ProductDetail, ProductWeeklySales } from "../api/types";
import { WeeklySalesChart } from "../components/charts/WeeklySalesChart";
import { ProductLabel, VisitBadge } from "../components/common/ProductLabel";
import { EmptyState, LoadState, PageHeader, SectionCard, StatusBadge } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { downloadCsv } from "../utils/export";
import { decimal, historicalDate, number } from "../utils/format";
import { filterProducts } from "../utils/retailPresentation";

const pageSize = 8;

function ProductDetails({ product, weekly }: { product: ProductDetail; weekly: ProductWeeklySales[] }) {
  const stock = product.latest_stock_observation;
  const lastWeek = weekly.at(-1);
  const metrics = [
    { label: "Total Units Sold", value: number(product.sales.units_sold) },
    { label: "Revenue", value: decimal(product.sales.revenue) },
    { label: "Gross Profit", value: decimal(product.sales.gross_profit) },
    { label: "Latest Weekly Mean Price", value: lastWeek ? decimal(lastWeek.average_unit_price) : "Unavailable" },
  ];

  return (
    <SectionCard className="product-detail" title={product.name || "Product " + product.product_id}
      action={<VisitBadge present={product.present_at_latest_machine_visit} />}>
      <div className="product-detail-meta">
        <StatusBadge tone="blue">{product.category || "Category unavailable"}</StatusBadge>
        <span>ID {product.product_id} · {product.manufacturer || "Manufacturer unavailable"}</span>
      </div>
      <h3 className="panel-label">Historical sales performance</h3>
      {product.sales.slot_observations ? (
        <>
          <dl className="product-metrics">
            {metrics.map(({ label, value }) => (
              <div className="inset" key={label}><dt>{label}</dt><dd>{value}</dd></div>
            ))}
          </dl>
          <p className="text-muted">Source currency unspecified.</p>
        </>
      ) : <EmptyState>No sales observations are available.</EmptyState>}
      <div className="inset product-stock">
        <h3 className="panel-label">Latest Recorded Stock</h3>
        {stock ? (
          <>
            <p>{historicalDate(stock.visited_at)} · {number(stock.slot_count)} recorded slots</p>
            <div>
              <span>Ending stock <strong>{number(stock.ending_stock)} units</strong></span>
              <span>Capacity <strong>{number(stock.capacity)} units</strong></span>
            </div>
            {stock.capacity > 0 && stock.ending_stock >= 0 && stock.ending_stock <= stock.capacity && (
              <progress aria-label="Recorded ending stock against capacity" value={stock.ending_stock} max={stock.capacity} />
            )}
            <div><span>Arrival stock <strong>{number(stock.arrival_stock)} units</strong></span></div>
          </>
        ) : <EmptyState>No stock observation is available for this product.</EmptyState>}
      </div>
      <h3 className="panel-label">Weekly Sales History</h3>
      {weekly.length ? (
        <div className="inset product-sales-chart">
          <WeeklySalesChart weekly={weekly} height={176} label={"Weekly recorded units sold for " + product.name} />
        </div>
      ) : <EmptyState>No weekly sales observations are available.</EmptyState>}
      <Link className="btn btn-ghost" to={"/planning?tab=forecast&product=" + product.product_id}>
        View saved forecast
      </Link>
    </SectionCard>
  );
}

export function ProductsPage() {
  const [params, setParams] = useSearchParams();
  const catalog = useResource("catalog", workspace.catalog);
  const products = catalog.state.status === "ready" ? catalog.state.data : null;
  const search = params.get("q") ?? "";
  const category = params.get("category") ?? "";
  const status = params.get("status");
  const presence = status === "final" || status === "historical" ? status : "";
  const results = products ? filterProducts(products, search, category, presence) : [];
  const categories = [...new Set(products?.map((item) => item.category).filter(Boolean))].sort();
  const requestedProduct = params.get("product");
  const selectedIndex = results.findIndex((product) => String(product.product_id) === requestedProduct);
  const pageCount = Math.max(1, Math.ceil(results.length / pageSize));
  const requestedPage = Number(params.get("page"));
  const page = Number.isSafeInteger(requestedPage) && requestedPage > 0
    ? Math.min(requestedPage, pageCount)
    : selectedIndex < 0 ? 1 : Math.floor(selectedIndex / pageSize) + 1;
  const visible = results.slice((page - 1) * pageSize, page * pageSize);
  const selected = requestedProduct === null ? visible[0] : results[selectedIndex];
  const detail = useResource(selected ? String(selected.product_id) : null,
    (signal) => workspace.product(selected!.product_id, signal));

  function setFilter(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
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

  function selectProduct(product: CatalogProduct) {
    const next = new URLSearchParams(params);
    next.set("product", String(product.product_id));
    setParams(next);
  }

  function exportProducts() {
    downloadCsv("products.csv", ["Product ID", "Product", "Category", "Manufacturer", "At Final Visit"],
      results.map((item) => [
        item.product_id, item.name, item.category, item.manufacturer,
        item.present_at_latest_machine_visit === undefined ? "" : item.present_at_latest_machine_visit ? "Yes" : "No",
      ]));
  }

  return (
    <>
      <PageHeader title="Products & Data" description="Historical catalog, sales, and recorded stock observations."
        actions={
          <>
            {products && <StatusBadge tone="blue"><Store size={13} /> {number(products.length)} historical products</StatusBadge>}
            <button type="button" className="btn btn-ghost" onClick={exportProducts} disabled={!results.length}>
              <Download size={14} /> Export CSV
            </button>
          </>
        }
      />
      <SectionCard className="product-filters">
        <label className="search-control">
          <Search size={16} aria-hidden="true" />
          <span className="sr-only">Search products</span>
          <input className="control" type="search" placeholder="Search by product name or ID…"
            value={search} onChange={(event) => setFilter("q", event.target.value)} />
        </label>
        <select className="control" aria-label="Category" value={category}
          onChange={(event) => setFilter("category", event.target.value)}>
          <option value="">All categories</option>
          {category && !categories.includes(category) && <option value={category}>{category}</option>}
          {categories.map((value) => <option key={value}>{value}</option>)}
        </select>
        <select className="control" aria-label="Final visit presence" value={presence}
          onChange={(event) => setFilter("status", event.target.value)}>
          <option value="">All final-visit statuses</option>
          <option value="final">At final visit</option>
          <option value="historical">Historical only</option>
        </select>
        {products && <StatusBadge tone="blue" dot>{number(results.length)} matching products</StatusBadge>}
      </SectionCard>
      <LoadState resource={catalog} loading="Loading product catalog…" />
      {products && (
        <div className="dashboard-columns">
          <SectionCard className="no-padding product-catalog">
            {visible.length ? (
              <>
                <div className="table-scroll">
                  <table className="data-table catalog-table" aria-label="Product catalog">
                    <thead><tr><th>Product</th><th>Category</th><th>Manufacturer</th><th>Final Visit</th></tr></thead>
                    <tbody>
                      {visible.map((product) => {
                        const active = product.product_id === selected?.product_id;
                        return (
                          <tr key={product.product_id} className={active ? "selectable selected" : "selectable"}
                            onClick={() => selectProduct(product)}>
                            <td>
                              <button type="button" className="catalog-product" aria-pressed={active}
                                onClick={(event) => {
                                  event.stopPropagation();
                                  selectProduct(product);
                                }}>
                                <ProductLabel product={{
                                  id: String(product.product_id),
                                  name: product.name || "Product " + product.product_id, category: product.category,
                                }} secondary={"ID " + product.product_id} />
                              </button>
                            </td>
                            <td>{product.category || "Unavailable"}</td>
                            <td>{product.manufacturer || "Unavailable"}</td>
                            <td><VisitBadge present={product.present_at_latest_machine_visit} /></td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
                <footer className="catalog-footer">
                  <span>Showing {(page - 1) * pageSize + 1}–{(page - 1) * pageSize + visible.length} of {results.length} products</span>
                  <div>
                    <button type="button" className="icon-button" aria-label="Previous page"
                      disabled={page === 1} onClick={() => goToPage(page - 1)}><ChevronLeft size={15} /></button>
                    <span>Page {page} of {pageCount}</span>
                    <button type="button" className="icon-button" aria-label="Next page"
                      disabled={page === pageCount} onClick={() => goToPage(page + 1)}><ChevronRight size={15} /></button>
                  </div>
                </footer>
              </>
            ) : <EmptyState>{products.length ? "No products match these filters." : "The historical catalog is empty."}</EmptyState>}
          </SectionCard>
          {requestedProduct !== null && !selected && (
            <SectionCard><EmptyState>The selected product is unavailable in this catalog view.</EmptyState></SectionCard>
          )}
          {selected && detail.state.status !== "ready" && (
            <SectionCard><LoadState resource={detail} loading="Loading selected product…"
              missing="The selected product is no longer available." /></SectionCard>
          )}
          {detail.state.status === "ready" &&
            <ProductDetails product={detail.state.data.detail} weekly={detail.state.data.weekly} />}
        </div>
      )}
    </>
  );
}
