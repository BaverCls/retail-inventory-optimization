import { useState } from "react";
import { Link, useOutletContext } from "react-router-dom";
import type { MachineSnapshot, Overview, ProductPerformance, WeeklySales } from "../api/types";
import { LineChart } from "../components/charts/LineChart";
import { Bar, EmptyState, Figures, LoadState, Segments } from "../components/common/Ui";
import { useResource, type Resource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";
import { trailingMean } from "../utils/chart";
import {
  annualChange, emptyShare, leadingProducts, salesTimeline, shortName, weekPosition, weeklyValue, type WeeklyMetric,
} from "../utils/retailPresentation";

export function OverviewPage() {
  const { t, decimal, historicalDate, number, rounded, share } = useLocale();
  const overview = useOutletContext<Resource<Overview>>();
  const weekly = useResource("weekly-sales", workspace.weeklySales);
  const machine = useResource("machine", workspace.machine);
  const products = useResource("product-performance", workspace.productPerformance);
  const view = overview.state.status === "ready" ? overview.state.data : null;

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{view?.visit_count ? t("machine", { id: view.pos_id }) : t("overview")}</h1>
          <p>{view?.visit_count
            ? t("visitPeriod", {
              products: number(view.historical_product_count), visits: number(view.visit_count),
              start: historicalDate(view.first_visit_at), end: historicalDate(view.last_visit_at),
            }) : t("overviewDescription")}</p>
        </div>
        {view && view.visit_count > 0 && <Figures items={[
          { label: t("totalUnits"), value: number(view.sales.units_sold), detail: t("acrossPeriod") },
          { label: t("revenue"), value: rounded(Number(view.sales.revenue), 2), exact: decimal(view.sales.revenue), detail: t("currency") },
          { label: t("grossProfit"), value: rounded(Number(view.sales.gross_profit), 2), exact: decimal(view.sales.gross_profit), detail: t("currency") },
          {
            label: t("emptyArrival"), value: share(view.empty_on_arrival_rate),
            detail: t("emptyArrivalDetail", { empty: number(view.sales.empty_on_arrival_count), total: number(view.sales.slot_observations) }),
          },
        ]} />}
      </div>
      <LoadState resource={overview} loading={t("loadingOverview")} />
      {view?.visit_count === 0 && <EmptyState>{t("noRetail")}</EmptyState>}
      <div className="columns">
        <section className="wide" aria-label={t("weeklyTrend")}>
          {weekly.state.status !== "ready" ? (
            <><h2>{t("weeklyTrend")}</h2><LoadState resource={weekly} loading={t("loadingWeekly")} /></>
          ) : weekly.state.data.length ? (
            <WeeklySection weekly={weekly.state.data}
              change={machine.state.status === "ready" ? machine.state.data.largest_assortment_change : null} />
          ) : <><h2>{t("weeklyTrend")}</h2><EmptyState>{t("noWeekly")}</EmptyState></>}
        </section>
        <section aria-label={t("machineAtFinal")}>
          <h2>{t("machineAtFinal")}</h2>
          <LoadState resource={machine} loading={t("loadingMachine")} />
          {machine.state.status === "ready" && (machine.state.data.slots.length
            ? <Machine data={machine.state.data} /> : <EmptyState>{t("noRetail")}</EmptyState>)}
          {view && view.visit_count > 0 && (
            <p className="small">{t("assortmentCounts", {
              final: number(view.latest_visit_product_count),
              earlier: number(view.historical_product_count - view.latest_visit_product_count),
            })}</p>
          )}
          <Link className="text-button" to="/planning?tab=assortment">{t("openAssortment")}</Link>
        </section>
      </div>
      <section className="section">
        {products.state.status !== "ready" ? (
          <><h2>{t("topProducts")}</h2><LoadState resource={products} loading={t("loadingCatalog")} /></>
        ) : products.state.data.items.length > 0 && view && (
          <TopProducts products={products.state.data.items} overview={view} />
        )}
      </section>
    </>
  );
}

const titles = {
  units: ["unitsFell", "unitsRose"], revenue: ["revenueFell", "revenueRose"], empty: ["emptyYears", "emptyYears"],
} as const;

function WeeklySection({ weekly, change }: {
  weekly: WeeklySales[];
  change: MachineSnapshot["largest_assortment_change"];
}) {
  const { t, historicalDate, number, rounded, share } = useLocale();
  const [metric, setMetric] = useState<WeeklyMetric>("units");
  const [range, setRange] = useState(0);
  const [table, setTable] = useState(false);
  const timeline = salesTimeline(weekly);
  const start = range ? Math.max(0, timeline.length - range) : 0;
  const all = timeline.map(({ record }) => record && weeklyValue(record, metric));
  const shown = timeline.slice(start);
  const format = (value: number) => metric === "empty" ? share(value)
    : metric === "revenue" ? rounded(value, 2) : t("unitsValue", { count: rounded(value, Number.isInteger(value) ? 0 : 1) });
  const years = annualChange(weekly, metric);
  const [fell, rose] = titles[metric];
  const isEmpty = metric === "empty";

  return (
    <>
      <h2>{years ? t(years.current <= years.previous ? fell : rose, {
        year: years.year, current: share(years.current), previous: share(years.previous),
        change: rounded(100 * Math.abs(years.current / years.previous - 1)),
      }) : t("weeklyTrend")}</h2>
      <div className="toolbar">
        <Segments label={t("measure")} value={metric} onChange={setMetric}
          options={[["units", t("unitsLabel")], ["revenue", t("revenue")], ["empty", t("emptySlots")]]} />
        <Segments label={t("period")} value={range} onChange={setRange}
          options={[[0, t("wholePeriod")], [52, t("weeksCount", { count: 52 })], [13, t("weeksCount", { count: 13 })]]} />
      </div>
      {table ? (
        <div className="table-scroll tall" tabIndex={0} role="group" aria-label={t("weeklyTable")}>
          <table>
            <thead><tr><th>{t("weekStarting")}</th><th className="num">{t("unitsSold")}</th>
              <th className="num">{t("revenue")}</th><th className="num">{t("emptySlots")}</th></tr></thead>
            <tbody>{[...shown].reverse().map(({ week, record }) => (
              <tr key={week}>
                <td>{historicalDate(week)}</td>
                {record ? <>
                  <td className="num">{number(record.units_sold)}</td>
                  <td className="num">{rounded(Number(record.revenue), 2)}</td>
                  <td className="num">{share(emptyShare(record))}</td>
                </> : <td className="num" colSpan={3}>{t("noRecord")}</td>}
              </tr>
            ))}</tbody>
          </table>
        </div>
      ) : (
        <LineChart height={396} weeks={shown.map(({ week }) => week)} label={t("weeklyChart")} format={format}
          axisFormat={isEmpty ? (value) => share(value) : undefined}
          series={[
            { key: "week", label: t("weekly"), values: all.slice(start), width: 1.5, color: isEmpty ? "var(--orange-pale)" : "var(--teal-pale)" },
            { key: "mean", label: t("eightWeekMean"), values: trailingMean(all).slice(start), width: 3, color: isEmpty ? "var(--orange)" : "var(--teal)" },
          ]}
          marker={change && range === 0 ? {
            index: weekPosition(timeline[0].week, change.visited_at),
            content: <><b>{historicalDate(change.visited_at)}</b><br />{t("assortmentChange", {
              added: change.products_added, removed: change.products_removed, before: change.slots_before, after: change.slots_after,
            })}</>,
          } : undefined} />
      )}
      <div className="legend">
        {!table && <>
          <span><i style={{ height: 2, background: isEmpty ? "var(--orange-pale)" : "var(--teal-pale)" }} />{t("weekly")}</span>
          <span><i style={{ background: isEmpty ? "var(--orange)" : "var(--teal)" }} />{t("eightWeekMean")}</span>
        </>}
        <button type="button" className="text-button" onClick={() => setTable(!table)}>{t(table ? "showChart" : "showTable")}</button>
      </div>
    </>
  );
}

function Machine({ data }: { data: MachineSnapshot }) {
  const { t, historicalDate, number } = useLocale();
  const [moment, setMoment] = useState<"arrival_stock" | "ending_stock">("arrival_stock");
  const [selectedId, setSelected] = useState<string | null>(null);
  const selected = data.slots.find(({ slot_id }) => slot_id === selectedId)
    ?? data.slots.find(({ arrival_stock }) => arrival_stock === 0) ?? data.slots[0];
  const trays = [...new Set(data.slots.map(({ tray_number }) => tray_number))];
  return (
    <>
      <p className="lead muted" style={{ marginBottom: 6 }}>{t("finalVisitOn", { date: historicalDate(data.visited_at) })}</p>
      <Segments label={t("stockMoment")} value={moment} onChange={setMoment}
        options={[["arrival_stock", t("onArrival")], ["ending_stock", t("afterVisit")]]} />
      <div className="machine">
        {trays.map((tray) => (
          <div className="tray" key={tray}>
            {data.slots.filter(({ tray_number }) => tray_number === tray).map((slot) => {
              const stock = slot[moment];
              const choose = () => setSelected(slot.slot_id);
              return (
                <button type="button" key={slot.slot_id} className={stock > 0 ? "slot" : "slot is-empty"}
                  aria-pressed={slot === selected} onClick={choose} onFocus={choose} onMouseEnter={choose}
                  aria-label={slot.slot_id + ", " + slot.product_name + ", " + t("unitsValue", { count: number(stock) })}>
                  <i style={{ height: slot.capacity > 0 ? Math.min(100, Math.max(0, 100 * stock / slot.capacity)) + "%" : 0 }} />
                  <b>{stock > 0 ? number(stock) : t("emptyTile")}</b>
                  <span>{shortName(slot.product_name)}</span>
                </button>
              );
            })}
          </div>
        ))}
      </div>
      <p aria-live="polite" style={{ marginTop: 14, minHeight: 46 }}>
        <Link to={"/products?product=" + selected.product_id}><b>{selected.product_name}</b></Link>{" "}
        <span className="muted">{selected.slot_id}</span><br />
        {t("slotDetail", {
          arrival: number(selected.arrival_stock), ending: number(selected.ending_stock), capacity: number(selected.capacity),
        })}
      </p>
    </>
  );
}

function TopProducts({ products, overview }: { products: ProductPerformance[]; overview: Overview }) {
  const { t, number, rounded, share } = useLocale();
  const { ranked, count, emptyPart } = leadingProducts(products);
  const top = ranked.slice(0, 10);
  const profit = (item: ProductPerformance) => Number(item.sales.gross_profit);
  const limit = Math.max(...top.map(({ sales }) => emptyShare(sales) ?? 0)) || 1;
  return (
    <>
      <h2>{count ? t("halfOfProfit", { count: number(count), share: share(emptyPart) }) : t("topProducts")}</h2>
      <div className="table-scroll" style={{ marginTop: 18 }}>
        <table className="min-600">
          <thead><tr>
            <th style={{ width: "30%" }}>{t("topProducts")}</th><th style={{ width: "35%" }}>{t("grossProfit")}</th>
            <th style={{ width: "35%" }}>{t("emptyRateOverall", { share: share(overview.empty_on_arrival_rate) })}</th>
          </tr></thead>
          <tbody>{top.map((item) => {
            const rate = emptyShare(item.sales);
            return (
              <tr key={item.product_id}>
                <th scope="row">
                  <Link to={"/products?product=" + item.product_id}>{shortName(item.name)}</Link>
                  {!item.present_at_latest_machine_visit && <span className="sub">{t("removed")}</span>}
                </th>
                <td><Bar after share={profit(item) / profit(top[0])} value={rounded(profit(item))} /></td>
                <td><Bar after share={(rate ?? 0) / limit} value={share(rate)} color="var(--orange)" /></td>
              </tr>
            );
          })}</tbody>
        </table>
      </div>
      <div className="inline" style={{ gap: "4px 32px", marginTop: 12 }}>
        <Link className="text-button" to="/products">{t("allProductsLink", { count: number(products.length) })}</Link>
        <Link className="text-button" to="/planning">{t("openPlanning")}</Link>
      </div>
    </>
  );
}
