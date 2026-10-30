import { useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  Boxes,
  CircleCheck,
  Download,
  Info,
  PackageCheck,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Timer,
  TrendingUp,
  Truck,
} from "lucide-react";
import {
  EmptyState,
  KpiCard,
  Notice,
  PageHeader,
  SectionCard,
  StatusBadge,
} from "../components/common/Ui";
import {
  assortmentResults,
  capacitySegments,
  featuredAssortmentIds,
  planningSummary,
  replenishmentRecommendations,
} from "../data/mock/planning";
import type { Tone } from "../types/viewModels";
import { downloadCsv } from "../utils/export";
import { money } from "../utils/format";
import "./planning.css";

const priorityTones: Record<string, Tone> = {
  High: "red",
  Medium: "amber",
  Low: "blue",
  None: "neutral",
};
const capacityCategories: Record<string, string[]> = {
  "Coffee & Tea": ["Coffee & Tea"],
  Bakery: ["Bakery"],
  Beverages: ["Beverages"],
  "Dairy & Alt": ["Dairy & Alt"],
  "Snacks & Pantry": ["Snacks", "Pantry"],
};

export function PlanningPage() {
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState("");
  const [showAll, setShowAll] = useState(false);
  const [capacitySelection, setCapacitySelection] = useState<string | null>(
    null,
  );
  const selectedId = params.get("product") ?? "P-014";
  const [message, setMessage] = useState("");
  const policyRef = useRef<HTMLDivElement>(null);
  const selectedCapacity = capacitySegments.find(
    (segment) => segment.label === capacitySelection,
  );
  const categoryFilter = capacitySelection
    ? capacityCategories[capacitySelection]
    : undefined;
  const selected = replenishmentRecommendations.find(
    (item) => item.product.id === selectedId,
  );
  const results = assortmentResults.filter(
    (row) =>
      (showAll ||
        search.trim() ||
        categoryFilter ||
        row.product.id === params.get("product") ||
        featuredAssortmentIds.includes(row.product.id)) &&
      (!categoryFilter || categoryFilter.includes(row.product.category)) &&
      `${row.product.id} ${row.product.name} ${row.product.category}`
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
  );
  const totalOrder = replenishmentRecommendations.reduce(
    (total, row) => total + row.product.recommendedOrder,
    0,
  );
  const requiringOrder = replenishmentRecommendations.filter(
    (row) => row.product.recommendedOrder > 0,
  ).length;

  function selectProduct(id: string) {
    const next = new URLSearchParams(params);
    next.set("product", id);
    setParams(next, { replace: true });
  }

  function inspectCapacity(label: string) {
    setCapacitySelection((current) => (current === label ? null : label));
    setSearch("");
  }

  function exportRecommendations() {
    downloadCsv(
      "demo-replenishment-recommendations.csv",
      [
        "Product",
        "Name",
        "Current stock",
        "Reorder point (s)",
        "Target stock (S)",
        "Recommended order",
        "Priority",
        "Lead time (days)",
      ],
      replenishmentRecommendations.map(({ product, priority }) => [
        product.id,
        product.name,
        product.stock,
        product.reorderPoint,
        product.targetStock,
        product.recommendedOrder,
        priority,
        product.leadTime,
      ]),
    );
    setMessage("Replenishment recommendations exported as CSV.");
  }

  return (
    <div className="planning-page">
      <PageHeader
        eyebrow="DECISION SUPPORT SYSTEM / SHELF & INVENTORY PLANNING"
        title="Assortment & Replenishment"
        description="Review shelf-capacity decisions, assortment results, and replenishment recommendations."
        actions={
          <button
            type="button"
            className="btn btn-secondary"
            disabled={!selected}
            title={
              selected
                ? "Inspect the selected product's saved policy"
                : "Select a product with an available policy in the queue"
            }
            onClick={() =>
              policyRef.current?.scrollIntoView({
                behavior: "smooth",
                block: "center",
              })
            }
          >
            <SlidersHorizontal size={15} /> View policy levels (s, S)
          </button>
        }
      />
      {!selected && (
        <Notice>
          No saved replenishment policy is available for{" "}
          {assortmentResults.find((row) => row.product.id === selectedId)
            ?.product.name ?? selectedId}
          . Select a product in the recommendation queue to inspect its saved
          policy.
        </Notice>
      )}
      <div className="planning-summary-strip">
        <div>
          <span className="icon-tile icon-red">
            <PackageCheck size={21} />
          </span>
          <div>
            <span className="planning-strip-label">
              PRODUCTS REQUIRING REPLENISHMENT
            </span>
            <strong>
              {requiringOrder} SKUs{" "}
              <StatusBadge tone="red">Review required</StatusBadge>
            </strong>
            <small>Current recommendation queue</small>
          </div>
        </div>
        <div>
          <span className="icon-tile icon-blue">
            <Truck size={21} />
          </span>
          <div>
            <span className="planning-strip-label">
              RECOMMENDED ORDER QUANTITY
            </span>
            <strong>{totalOrder} Units</strong>
            <small>Across {requiringOrder} product recommendations</small>
          </div>
        </div>
        <div>
          <span className="icon-tile icon-green">
            <Timer size={21} />
          </span>
          <div>
            <span className="planning-strip-label">
              ESTIMATED STOCK COVERAGE
            </span>
            <strong>{planningSummary.expectedCoverage}</strong>
            <small>Post-replenishment snapshot</small>
          </div>
        </div>
        <div>
          <span className="icon-tile icon-blue">
            <Boxes size={21} />
          </span>
          <div>
            <span className="planning-strip-label">
              SHELF SPACE UTILIZATION
            </span>
            <strong>
              91.1%{" "}
              <span className="planning-strip-unit">
                ({planningSummary.shelfUsed} / {planningSummary.shelfCapacity})
              </span>
            </strong>
            <small className="text-green">40 units of capacity available</small>
          </div>
        </div>
      </div>
      <div className="planning-section-title">
        <span />
        <div>
          <h2>Assortment & Shelf-Capacity Optimization</h2>
          <p>
            Product selection and capacity allocation under the current
            assortment.
          </p>
        </div>
      </div>
      <div className="planning-assortment-kpis">
        <KpiCard
          label="Selected products in assortment"
          value={
            <>
              {planningSummary.selectedProducts}{" "}
              <small>/ {planningSummary.totalProducts} products</small>
            </>
          }
          icon={<CircleCheck size={18} />}
          detail="8 products outside the selected assortment"
        />
        <KpiCard
          label="Shelf capacity used"
          value={
            <>
              {planningSummary.shelfUsed}{" "}
              <small>/ {planningSummary.shelfCapacity} units</small>
            </>
          }
          icon={<Boxes size={18} />}
          badge={<StatusBadge tone="green">91.1%</StatusBadge>}
          detail="40 units of available capacity"
          tone="green"
        />
        <KpiCard
          label="Expected monthly contribution"
          value={money(planningSummary.expectedContribution)}
          icon={<TrendingUp size={18} />}
          badge={
            <StatusBadge tone="green">
              {planningSummary.expectedContributionChange}
            </StatusBadge>
          }
          detail="Compared with the baseline snapshot"
        />
      </div>
      <SectionCard
        title="Shelf Capacity Distribution"
        subtitle="Select a segment to inspect its capacity and filter assortment candidates."
        action={<span className="text-muted">Total capacity: 450 units</span>}
        className="planning-capacity-card"
      >
        <div
          className="planning-capacity-bar"
          aria-label="Observed shelf allocation: 410 of 450 units used"
        >
          {capacitySegments.map((segment) => (
            <button
              type="button"
              key={segment.label}
              style={{ flex: segment.units, background: segment.color }}
              aria-label={`Inspect ${segment.label} capacity: ${segment.units} units`}
              aria-pressed={capacitySelection === segment.label}
              onClick={() => inspectCapacity(segment.label)}
            >
              <span>{segment.label}</span>
            </button>
          ))}
        </div>
        <div className="planning-capacity-legend">
          {capacitySegments.map((segment) => (
            <span key={segment.label}>
              <i style={{ background: segment.color }} />
              {segment.label}: <strong>{segment.units} units</strong>
            </span>
          ))}
        </div>
        {selectedCapacity && (
          <div className="planning-capacity-detail" role="status">
            <span>
              <strong>{selectedCapacity.label}</strong> ·{" "}
              {selectedCapacity.units} of {planningSummary.shelfCapacity} units
              ·{" "}
              {(
                (selectedCapacity.units / planningSummary.shelfCapacity) *
                100
              ).toFixed(1)}
              % of capacity
              {selectedCapacity.label === "Available"
                ? " · unallocated capacity"
                : " · candidates filtered below"}
            </span>
            <button
              className="text-link"
              type="button"
              onClick={() => {
                setCapacitySelection(null);
                setSearch("");
              }}
            >
              Clear selection
            </button>
          </div>
        )}
      </SectionCard>
      <div className="planning-assortment-anchor">
        <SectionCard
          title="Assortment Results"
          subtitle="Selected and excluded candidates from the current assortment snapshot."
          action={
            <label className="planning-search">
              <Search size={15} />
              <span className="sr-only">Filter assortment candidates</span>
              <input
                type="search"
                placeholder="Filter candidate products…"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </label>
          }
          className="planning-assortment-table"
        >
          {(search || categoryFilter) && (
            <div className="planning-filter-summary">
              <span>
                {categoryFilter
                  ? `Category: ${capacitySelection}`
                  : "All categories"}
                {search ? ` · Search: ${search}` : ""}
              </span>
              <button
                type="button"
                className="text-link"
                onClick={() => {
                  setSearch("");
                  setCapacitySelection(null);
                }}
              >
                <RotateCcw size={12} /> Clear filters
              </button>
            </div>
          )}
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Assortment decision</th>
                  <th className="numeric">Expected monthly contribution</th>
                  <th>Shelf requirement</th>
                  <th className="numeric">Capacity share</th>
                  <th>Optimization status</th>
                </tr>
              </thead>
              <tbody>
                {results.map(({ product, ...row }) => (
                  <tr
                    key={product.id}
                    className={`${row.selected ? "" : "planning-excluded"} ${product.id === params.get("product") ? "planning-selected-row" : ""}`}
                  >
                    <td>
                      <Link
                        className="planning-product-cell"
                        to={`/products?product=${product.id}`}
                      >
                        <span className="planning-product-code">
                          {product.id.replace("P-", "")}
                        </span>
                        <div>
                          <strong>Product {product.id}</strong>
                          <small>{product.name}</small>
                        </div>
                      </Link>
                    </td>
                    <td>
                      <StatusBadge tone={row.selected ? "green" : "neutral"}>
                        {row.selected ? "Yes · Active" : "Excluded"}
                      </StatusBadge>
                    </td>
                    <td className="numeric">
                      <strong>{money(row.expectedContribution)}</strong>
                    </td>
                    <td>{product.shelfRequirement} units</td>
                    <td className="numeric">{row.capacityShare}</td>
                    <td>
                      <StatusBadge tone={row.tone}>{row.status}</StatusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {results.length === 0 && (
            <EmptyState>
              No assortment candidates match these filters. Clear the filters to
              see the saved assortment.
            </EmptyState>
          )}
          <div className="planning-table-footer">
            <span>
              Showing {results.length} of {planningSummary.totalProducts}{" "}
              candidates
            </span>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => {
                if (search || categoryFilter) {
                  setSearch("");
                  setCapacitySelection(null);
                  setShowAll(true);
                } else setShowAll((value) => !value);
              }}
            >
              {search || categoryFilter
                ? "Clear filters & view all"
                : showAll
                  ? "Show featured candidates"
                  : "View all 26 candidates"}
            </button>
          </div>
        </SectionCard>
      </div>
      <div className="planning-section-title planning-section-green">
        <span />
        <div>
          <h2>Replenishment Planning & (s, S) Policies</h2>
          <p>
            Review stock positions, reorder points, and target stock levels.
          </p>
        </div>
        <span className="planning-cadence">
          Planning snapshot · {planningSummary.snapshot}
        </span>
      </div>
      <div className="planning-replenishment-grid">
        <SectionCard
          title={
            <>
              <PackageCheck size={17} /> Replenishment Recommendations Queue
            </>
          }
          action={
            <StatusBadge tone="red">
              {requiringOrder} recommendations
            </StatusBadge>
          }
          className="planning-queue"
        >
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th className="numeric">Current stock</th>
                  <th className="numeric">Reorder point (s)</th>
                  <th className="numeric">Target stock (S)</th>
                  <th className="numeric">Recommended order</th>
                  <th>Priority</th>
                  <th className="numeric">Lead time</th>
                </tr>
              </thead>
              <tbody>
                {replenishmentRecommendations.map(({ product, priority }) => (
                  <tr
                    key={product.id}
                    className={
                      selectedId === product.id ? "planning-selected-row" : ""
                    }
                  >
                    <td>
                      <button
                        className="planning-product-button"
                        type="button"
                        aria-pressed={selectedId === product.id}
                        onClick={() => selectProduct(product.id)}
                        aria-controls="planning-policy-details"
                      >
                        <strong>Product {product.id}</strong>
                        <small>{product.name}</small>
                      </button>
                    </td>
                    <td
                      className={`numeric ${priority === "High" ? "text-red" : ""}`}
                    >
                      <strong>{product.stock}</strong>
                    </td>
                    <td className="numeric">{product.reorderPoint}</td>
                    <td className="numeric">{product.targetStock}</td>
                    <td className="numeric">
                      <StatusBadge
                        tone={product.recommendedOrder ? "blue" : "green"}
                      >
                        {product.recommendedOrder} units
                      </StatusBadge>
                    </td>
                    <td>
                      <StatusBadge tone={priorityTones[priority]}>
                        {priority}
                      </StatusBadge>
                    </td>
                    <td className="numeric">
                      {product.leadTime}{" "}
                      {product.leadTime === 1 ? "day" : "days"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="planning-table-footer">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={exportRecommendations}
            >
              <Download size={15} /> Export recommendations
            </button>
            <span>
              Total recommended: <strong>{totalOrder} units</strong>
            </span>
          </div>
        </SectionCard>
        <div
          ref={policyRef}
          className="planning-policy-anchor"
          id="planning-policy-details"
        >
          {selected && (
            <SectionCard
              title="Inventory Position Policy (s, S)"
              subtitle={`${selected.product.id} · ${selected.product.name}`}
              className="planning-policy-card"
              action={
                <Link
                  className="inline-link"
                  to={`/products?product=${selected.product.id}`}
                >
                  Product details <ArrowRight size={13} />
                </Link>
              }
            >
              <div className="planning-policy-visual">
                <div className="planning-policy-visual-heading">
                  <span>Stock position</span>
                  <StatusBadge tone={priorityTones[selected.priority]}>
                    {selected.priority === "None"
                      ? "Healthy"
                      : `${selected.priority} priority`}
                  </StatusBadge>
                </div>
                <div
                  className="planning-policy-track"
                  aria-label={`Current stock ${selected.product.stock} units, reorder point ${selected.product.reorderPoint}, target stock ${selected.product.targetStock}`}
                >
                  <div
                    className="planning-policy-current"
                    style={{
                      width: `${Math.min((selected.product.stock / selected.product.targetStock) * 100, 100)}%`,
                      background:
                        selected.priority === "High" ? "#c92d35" : "#0755d7",
                    }}
                  >
                    {selected.product.stock}
                  </div>
                  <span
                    className="planning-policy-marker"
                    style={{
                      left: `${Math.min((selected.product.reorderPoint / selected.product.targetStock) * 100, 100)}%`,
                    }}
                  >
                    <b>s = {selected.product.reorderPoint}</b>
                  </span>
                  <span className="planning-policy-target">
                    <b>S = {selected.product.targetStock}</b>
                  </span>
                </div>
                <div className="planning-policy-axis">
                  <span>0 units</span>
                  <span>{selected.product.targetStock} units</span>
                </div>
                <p className="planning-policy-note">
                  <Info size={15} />
                  {selected.note}
                </p>
              </div>
              <dl className="planning-policy-values">
                <div>
                  <dt>
                    <i className="planning-dot-stock" />
                    Current stock
                  </dt>
                  <dd>{selected.product.stock} units</dd>
                </div>
                <div>
                  <dt>
                    <i className="planning-dot-reorder" />
                    Reorder point (s)
                  </dt>
                  <dd>{selected.product.reorderPoint} units</dd>
                </div>
                <div>
                  <dt>
                    <i className="planning-dot-target" />
                    Target stock level (S)
                  </dt>
                  <dd>{selected.product.targetStock} units</dd>
                </div>
                <div>
                  <dt>Recommended order</dt>
                  <dd className="text-blue">
                    {selected.product.recommendedOrder} units
                  </dd>
                </div>
                <div>
                  <dt>Expected lead time</dt>
                  <dd className="text-green">
                    {selected.product.leadTime}{" "}
                    {selected.product.leadTime === 1 ? "day" : "days"}
                  </dd>
                </div>
              </dl>
            </SectionCard>
          )}
          {!selected && (
            <SectionCard title="Inventory Position Policy (s, S)">
              <EmptyState>
                Select an available product in the queue to view its exact
                stock, reorder point, and target level.
              </EmptyState>
            </SectionCard>
          )}
        </div>
      </div>
      {message && <Notice>{message}</Notice>}
    </div>
  );
}
