import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import type { ProductPerformance } from "../api/types";
import { LineChart } from "../components/charts/LineChart";
import { EmptyState, Figures, LoadState, Segments, Select } from "../components/common/Ui";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import { categoryLabel } from "../i18n/messages";
import { axisLimits, condensed, linePath, trailingMean } from "../utils/chart";
import { downloadCsv } from "../utils/export";
import { RECOMMENDED_VISITS } from "../utils/planPresentation";
import { emptyShare, filterProducts, sortProducts, type ProductSort } from "../utils/retailPresentation";

export function ProductsPage() {
  const { t, language, number, rounded, share } = useLocale();
  const [params, setParams] = useSearchParams();
  const [sort, setSort] = useState<{ key: ProductSort; descending: boolean }>({ key: "profit", descending: true });
  const catalog = useResource("product-performance", workspace.productPerformance);
  const data = catalog.state.status === "ready" ? catalog.state.data : null;
  const products = data?.items ?? [];
  const search = params.get("q") ?? "";
  const category = params.get("category") ?? "";
  const status = params.get("status");
  const presence = status === "final" || status === "historical" ? status : "";
  const results = sortProducts(filterProducts(products, search, category, presence), sort.key, sort.descending, language);
  const categories = [...new Set(products.map((item) => item.category).filter(Boolean))].sort();
  const requested = params.get("product");
  const selected = requested === null ? results[0] : results.find((item) => String(item.product_id) === requested);

  function setFilter(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    next.delete("product");
    setParams(next, { replace: key === "q" });
  }

  function selectProduct(id: number) {
    const next = new URLSearchParams(params);
    next.set("product", String(id));
    setParams(next, { replace: true });
  }

  function exportProducts() {
    downloadCsv("products.csv",
      ["Product ID", "Product", "Category", "Manufacturer", "At Final Visit", "Units Sold", "Revenue", "Gross Profit"],
      results.map((item) => [
        item.product_id, item.name, item.category, item.manufacturer,
        item.present_at_latest_machine_visit === undefined ? "" : item.present_at_latest_machine_visit ? "Yes" : "No",
        item.sales.units_sold, Number(item.sales.revenue), Number(item.sales.gross_profit),
      ]));
  }

  function column(key: ProductSort, label: string, className?: string) {
    const active = sort.key === key;
    return (
      <th scope="col" className={className} aria-sort={active ? (sort.descending ? "descending" : "ascending") : "none"}>
        <button type="button" className="sort-button"
          onClick={() => setSort({ key, descending: active ? !sort.descending : key !== "name" })}>
          {label}{active && (sort.descending ? " ↓" : " ↑")}
        </button>
      </th>
    );
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{t("products")}</h1>
          <p>{t("catalogDescription")}</p>
        </div>
        <button type="button" className="text-button" title={t("exportHint")} onClick={exportProducts} disabled={!results.length}>
          {t("exportCsv")}
        </button>
      </div>
      <div className="toolbar start" style={{ marginBottom: 22 }}>
        <label>
          <span className="sr-only">{t("searchProducts")}</span>
          <input className="control" style={{ width: 290 }} type="search" placeholder={t("searchPlaceholder")}
            value={search} onChange={(event) => setFilter("q", event.target.value)} />
        </label>
        <Select hideLabel label={t("category")} value={category} onChange={(value) => setFilter("category", value)}>
          <option value="">{t("allCategories")}</option>
          {category && !categories.includes(category) && <option value={category}>{category}</option>}
          {categories.map((value) => <option key={value} value={value}>{categoryLabel(t, value)}</option>)}
        </Select>
        <Segments label={t("finalPresence")} value={presence} onChange={(value) => setFilter("status", value)}
          options={[["", t("all")], ["final", t("inMachine")], ["historical", t("removedProducts")]]} />
      </div>
      <LoadState resource={catalog} loading={t("loadingCatalog")} />
      {data && (
        <div className="columns reverse">
          <section className="wide" aria-label={t("catalog")}>
            {results.length ? (
              <div className="table-scroll tall catalog" tabIndex={0} role="group" aria-label={t("catalog")}>
                <table className="min-600">
                  <thead><tr>
                    {column("name", t("product"))}
                    <th scope="col" style={{ width: "20%" }}>{t("salesHistory")}</th>
                    {column("units", t("unitsLabel"), "num")}
                    {column("profit", t("grossProfit"), "num")}
                    {column("empty", t("emptyArrivalShort"), "num")}
                  </tr></thead>
                  <tbody>{results.map((item) => {
                    const active = item === selected;
                    const rate = emptyShare(item.sales);
                    const trend = condensed(item.weekly_units);
                    return (
                      <tr key={item.product_id} className={active ? "selectable selected" : "selectable"}
                        onClick={() => selectProduct(item.product_id)}>
                        <td>
                          <button type="button" className="row-button" aria-pressed={active} onClick={(event) => {
                            event.stopPropagation();
                            selectProduct(item.product_id);
                          }}>
                            {item.name || t("productWithId", { id: item.product_id })}
                            <span className="sub">
                              {[item.manufacturer || t("manufacturerUnavailable"), item.category ? categoryLabel(t, item.category) : t("categoryUnavailable")].join(", ")}
                              {item.present_at_latest_machine_visit === false && ", " + t("removed")}
                            </span>
                          </button>
                        </td>
                        <td>
                          <svg className="spark" viewBox="0 0 1000 300" preserveAspectRatio="none" aria-hidden="true">
                            <path d={linePath(trend, [0, axisLimits([trend])[1]])} fill="none" stroke="var(--teal)"
                              strokeWidth="1.75" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
                          </svg>
                        </td>
                        <td className="num">{number(item.sales.units_sold)}</td>
                        <td className="num">{rounded(Number(item.sales.gross_profit))}</td>
                        <td><div className="mini">{share(rate)}
                          <span><i style={{ width: Math.min(100, 250 * (rate ?? 0)) + "%" }} /></span></div></td>
                      </tr>
                    );
                  })}</tbody>
                </table>
              </div>
            ) : products.length ? (
              <div className="notice load-error">
                <span role="status">{t("noMatches")}</span>
                <button type="button" className="text-button" onClick={() => setParams({})}>{t("clearFilters")}</button>
              </div>
            ) : <EmptyState>{t("emptyCatalog")}</EmptyState>}
            <p className="small" aria-live="polite">
              {t("showingProducts", { count: number(results.length), total: number(products.length) })}
            </p>
          </section>
          <section className="product-detail" aria-label={t("selectedProduct")}>
            {selected ? <ProductDetails key={selected.product_id} product={selected} weeks={data.weeks} />
              : requested !== null && <EmptyState>{t("selectedProductMissing")}</EmptyState>}
          </section>
        </div>
      )}
    </>
  );
}

function ProductDetails({ product, weeks }: { product: ProductPerformance; weeks: string[] }) {
  const { t, decimal, historicalDate, number, rounded, share } = useLocale();
  const id = product.product_id;
  const detail = useResource("product:" + id, (signal) => workspace.product(id, signal));
  const machine = useResource("machine", workspace.machine);
  const overview = useResource("overview", workspace.overview);
  const plan = useResource("ie2-plan", workspace.ie2Plan);
  const saved = detail.state.status === "ready" ? detail.state.data : null;
  const stock = saved?.detail.latest_stock_observation;
  const lastWeek = saved?.weekly.at(-1);
  const slots = machine.state.status === "ready"
    ? machine.state.data.slots.filter((slot) => slot.product_id === id).map((slot) => slot.slot_id) : [];
  const planned = plan.state.status === "ready"
    ? plan.state.data.plan.schedules.find((item) => item.visits_per_week === RECOMMENDED_VISITS)
      ?.products.find((item) => item.product_id === id) : undefined;
  const machineRate = overview.state.status === "ready" ? overview.state.data.empty_on_arrival_rate : null;
  const name = product.name || t("productWithId", { id });
  const { sales, weekly_units: units } = product;
  const scale = stock ? Math.max(stock.capacity, stock.arrival_stock, stock.ending_stock) || 1 : 1;

  return (
    <>
      <h2>{name}</h2>
      <p className="lead muted">
        {product.category ? categoryLabel(t, product.category) : t("categoryUnavailable")}, {product.manufacturer || t("manufacturerUnavailable")}.{" "}
        {t("identifier", { id })}.{" "}
        {product.present_at_latest_machine_visit === undefined ? t("unavailable")
          : !product.present_at_latest_machine_visit ? t("historicalOnly")
            : slots.length ? t("atFinalSlots", { slots: slots.join(", ") }) : t("atFinal")}
      </p>
      {sales.slot_observations ? (
        <>
          <Figures compact items={[
            { label: t("totalUnits"), value: number(sales.units_sold) },
            { label: t("revenue"), value: rounded(Number(sales.revenue), 2), exact: decimal(sales.revenue) },
            { label: t("grossProfit"), value: rounded(Number(sales.gross_profit), 2), exact: decimal(sales.gross_profit) },
            {
              label: t("weeklyMeanPrice"), exact: lastWeek ? decimal(lastWeek.average_unit_price) : undefined,
              value: lastWeek ? rounded(Number(lastWeek.average_unit_price), 2) : detail.state.status === "loading" ? "…" : t("unavailable"),
            },
          ]} />
          <p className="small">{t("currencySentence")}</p>
        </>
      ) : <EmptyState>{t("noSales")}</EmptyState>}
      <h3>{t("weeklyHistory")}</h3>
      {units.some((value) => value !== null) ? (
        <>
          <LineChart height={190} weeks={weeks} label={t("productWeeklyChart", { product: name })}
            format={(value) => t("unitsValue", { count: rounded(value, Number.isInteger(value) ? 0 : 1) })}
            series={[
              { key: "week", label: t("weekly"), values: units, width: 1.5, color: "var(--teal-pale)" },
              { key: "mean", label: t("eightWeekMean"), values: trailingMean(units), width: 3, color: "var(--teal)" },
            ]} />
          <div className="legend">
            <span><i style={{ height: 2, background: "var(--teal-pale)" }} />{t("weekly")}</span>
            <span><i style={{ background: "var(--teal)" }} />{t("eightWeekMean")}</span>
          </div>
        </>
      ) : <EmptyState>{t("noWeekly")}</EmptyState>}
      {sales.slot_observations > 0 && (
        <>
          <h3>{t("emptyArrival")}</h3>
          <p>{t("productEmpty", {
            total: number(sales.slot_observations), empty: number(sales.empty_on_arrival_count),
            share: share(emptyShare(sales)), machine: share(machineRate),
          })}</p>
        </>
      )}
      <h3>{stock ? t("recordedStockOn", { date: historicalDate(stock.visited_at) }) : t("recordedStock")}</h3>
      <LoadState resource={detail} loading={t("loadingProduct")} missing={t("productGone")} />
      {saved && (stock ? (
        <>
          <div className="stock-bar" role="img" aria-label={t("stockProgress")}>
            <i style={{ width: 100 * Math.max(0, stock.ending_stock) / scale + "%" }} />
            <i style={{ width: 100 * Math.max(0, stock.arrival_stock) / scale + "%" }} />
          </div>
          <p>{t("stockDetail", {
            arrival: number(stock.arrival_stock), ending: number(stock.ending_stock),
            slots: number(stock.slot_count), capacity: number(stock.capacity),
          })}</p>
          <div className="legend" style={{ marginTop: 8 }}>
            <span><i className="cell" style={{ background: "var(--teal)" }} />{t("arrivalStock")}</span>
            <span><i className="cell" style={{ background: "var(--teal-mid)" }} />{t("endingStock")}</span>
          </div>
          {(stock.arrival_stock > stock.capacity || stock.ending_stock > stock.capacity) && <p className="small">{t("stockAnomaly")}</p>}
        </>
      ) : <EmptyState>{t("noStock")}</EmptyState>)}
      {planned && (
        <>
          <h3>{t("planForVisits", { visits: RECOMMENDED_VISITS })}</h3>
          <p>{t(planned.observed_slots === planned.dp_slots ? "productPlanKept" : "productPlanChanged", {
            before: planned.observed_slots, after: planned.dp_slots, reorder: planned.reorder_point,
            target: planned.target_stock, abc: planned.abc,
          })}</p>
        </>
      )}
      <Link className="primary" to={"/planning?tab=forecast&product=" + id}>{t("viewForecast")}</Link>
    </>
  );
}
