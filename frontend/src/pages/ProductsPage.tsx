import { ChevronLeft, ChevronRight, Download, Search, Store } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import type { CatalogProduct, ProductDetail, ProductWeeklySales } from "../api/types";
import { WeeklySalesChart } from "../components/charts/WeeklySalesChart";
import { ProductLabel, VisitBadge } from "../components/common/ProductLabel";
import { EmptyState, LoadState, PageHeader, SectionCard, StatusBadge } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { downloadCsv } from "../utils/export";
import { useLocale } from "../i18n/locale";
import { filterProducts } from "../utils/retailPresentation";

const pageSize = 8;

function ProductDetails({ product, weekly }: { product: ProductDetail; weekly: ProductWeeklySales[] }) {
  const { t, decimal, historicalDate, number } = useLocale();
  const stock = product.latest_stock_observation;
  const lastWeek = weekly.at(-1);
  const metrics = [
    { label: t("totalUnits"), value: number(product.sales.units_sold) },
    { label: t("revenue"), value: decimal(product.sales.revenue) },
    { label: t("grossProfit"), value: decimal(product.sales.gross_profit) },
    { label: t("weeklyMeanPrice"), value: lastWeek ? decimal(lastWeek.average_unit_price) : t("unavailable") },
  ];

  return (
    <SectionCard className="product-detail" title={product.name || t("productWithId", { id: product.product_id })}
      action={<VisitBadge present={product.present_at_latest_machine_visit} />}>
      <div className="product-detail-meta">
        <StatusBadge tone="blue">{product.category || t("categoryUnavailable")}</StatusBadge>
        <span>{t("identifier", { id: product.product_id })} · {product.manufacturer || t("manufacturerUnavailable")}</span>
      </div>
      <h3 className="panel-label">{t("historicalSalesPerformance")}</h3>
      {product.sales.slot_observations ? (
        <>
          <dl className="product-metrics">
            {metrics.map(({ label, value }) => (
              <div className="inset" key={label}><dt>{label}</dt><dd>{value}</dd></div>
            ))}
          </dl>
          <p className="text-muted">{t("currencySentence")}</p>
        </>
      ) : <EmptyState>{t("noSales")}</EmptyState>}
      <div className="inset product-stock">
        <h3 className="panel-label">{t("recordedStock")}</h3>
        {stock ? (
          <>
            <p>{t("stockSlots", { date: historicalDate(stock.visited_at), count: number(stock.slot_count) })}</p>
            <div>
              <span>{t("endingStock")} <strong>{t("unitsValue", { count: number(stock.ending_stock) })}</strong></span>
              <span>{t("capacity")} <strong>{t("unitsValue", { count: number(stock.capacity) })}</strong></span>
            </div>
            {stock.capacity > 0 && stock.ending_stock >= 0 && stock.ending_stock <= stock.capacity && (
              <progress aria-label={t("stockProgress")} value={stock.ending_stock} max={stock.capacity} />
            )}
            <div><span>{t("arrivalStock")} <strong>{t("unitsValue", { count: number(stock.arrival_stock) })}</strong></span></div>
            {(stock.arrival_stock > stock.capacity || stock.ending_stock > stock.capacity) && (
              <p className="notice">{t("stockAnomaly")}</p>
            )}
          </>
        ) : <EmptyState>{t("noStock")}</EmptyState>}
      </div>
      <h3 className="panel-label">{t("weeklyHistory")}</h3>
      {weekly.length ? (
        <div className="inset product-sales-chart">
          <WeeklySalesChart weekly={weekly} height={176} label={t("productWeeklyChart", { product: product.name || t("productWithId", { id: product.product_id }) })} />
        </div>
      ) : <EmptyState>{t("noWeekly")}</EmptyState>}
      <Link className="btn btn-ghost" to={"/planning?tab=forecast&product=" + product.product_id}>
        {t("viewForecast")}
      </Link>
    </SectionCard>
  );
}

export function ProductsPage() {
  const { t, number } = useLocale();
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
      <PageHeader title={t("products")} description={t("catalogDescription")}
        actions={
          <>
            {products && <StatusBadge tone="blue"><Store size={13} /> {t("catalogCount", { count: number(products.length) })}</StatusBadge>}
            <button type="button" className="btn btn-ghost" title={t("exportHint")} onClick={exportProducts} disabled={!results.length}>
              <Download size={14} /> {t("exportCsv")}
            </button>
          </>
        }
      />
      <SectionCard className="product-filters">
        <label className="search-control">
          <Search size={16} aria-hidden="true" />
          <span className="sr-only">{t("searchProducts")}</span>
          <input className="control" type="search" placeholder={t("searchPlaceholder")}
            value={search} onChange={(event) => setFilter("q", event.target.value)} />
        </label>
        <select className="control" aria-label={t("category")} value={category}
          onChange={(event) => setFilter("category", event.target.value)}>
          <option value="">{t("allCategories")}</option>
          {category && !categories.includes(category) && <option value={category}>{category}</option>}
          {categories.map((value) => <option key={value}>{value}</option>)}
        </select>
        <select className="control" aria-label={t("finalPresence")} value={presence}
          onChange={(event) => setFilter("status", event.target.value)}>
          <option value="">{t("allVisitStatuses")}</option>
          <option value="final">{t("atFinal")}</option>
          <option value="historical">{t("historicalOnly")}</option>
        </select>
        {products && <StatusBadge tone="blue" dot>{t("matches", { count: number(results.length) })}</StatusBadge>}
      </SectionCard>
      <LoadState resource={catalog} loading={t("loadingCatalog")} />
      {products && (
        <div className="dashboard-columns">
          <SectionCard className="no-padding product-catalog">
            {visible.length ? (
              <>
                <div className="table-scroll">
                  <table className="data-table catalog-table" aria-label={t("catalog")}>
                    <thead><tr><th>{t("product")}</th><th>{t("category")}</th><th>{t("manufacturer")}</th><th>{t("finalVisit")}</th></tr></thead>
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
                                  name: product.name || t("productWithId", { id: product.product_id }), category: product.category,
                                }} secondary={t("identifier", { id: product.product_id })} />
                              </button>
                            </td>
                            <td>{product.category || t("unavailable")}</td>
                            <td>{product.manufacturer || t("unavailable")}</td>
                            <td><VisitBadge present={product.present_at_latest_machine_visit} /></td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
                <footer className="catalog-footer">
                  <span>{t("showingProducts", { start: number((page - 1) * pageSize + 1), end: number((page - 1) * pageSize + visible.length), total: number(results.length) })}</span>
                  <div>
                    <button type="button" className="icon-button" aria-label={t("previousPage")}
                      disabled={page === 1} onClick={() => goToPage(page - 1)}><ChevronLeft size={15} /></button>
                    <span>{t("pageOf", { page: number(page), total: number(pageCount) })}</span>
                    <button type="button" className="icon-button" aria-label={t("nextPage")}
                      disabled={page === pageCount} onClick={() => goToPage(page + 1)}><ChevronRight size={15} /></button>
                  </div>
                </footer>
              </>
            ) : <EmptyState>{products.length ? t("noMatches") : t("emptyCatalog")}</EmptyState>}
          </SectionCard>
          {requestedProduct !== null && !selected && (
            <SectionCard><EmptyState>{t("selectedProductMissing")}</EmptyState></SectionCard>
          )}
          {selected && detail.state.status !== "ready" && (
            <SectionCard><LoadState resource={detail} loading={t("loadingProduct")}
              missing={t("productGone")} /></SectionCard>
          )}
          {detail.state.status === "ready" &&
            <ProductDetails product={detail.state.data.detail} weekly={detail.state.data.weekly} />}
        </div>
      )}
    </>
  );
}
