import { Boxes, Ruler, Wallet } from "lucide-react";
import { Link } from "react-router-dom";
import {
  InventoryBadge,
  ProductLabel,
} from "../components/common/ProductLabel";
import { KpiCard, SectionCard, StatusBadge } from "../components/common/Ui";
import { getAssortment, getReplenishment } from "../data/workspace";
import { money } from "../utils/format";

export function AssortmentTab() {
  const assortment = getAssortment();

  return (
    <>
      <div className="kpi-grid three-kpis">
        <KpiCard
          label="Selected Products"
          value={assortment.selectedCount}
          detail={`of ${assortment.results.length} candidates`}
          icon={<Boxes />}
        />
        <KpiCard
          label="Capacity Used"
          value={assortment.capacityUsed}
          detail={`of ${assortment.capacityLimit} planning units`}
          icon={<Ruler />}
        />
        <KpiCard
          label="Expected Contribution"
          value={money(assortment.objective)}
          icon={<Wallet />}
        />
      </div>
      <SectionCard
        title="Algorithm Comparison"
        subtitle="Saved capacity-constrained knapsack results"
      >
        <div className="table-scroll">
          <table className="data-table plan-table">
            <thead>
              <tr>
                <th>Algorithm</th>
                <th className="numeric">Objective Value</th>
                <th className="numeric">Capacity Used</th>
                <th className="numeric">Runtime</th>
              </tr>
            </thead>
            <tbody>
              {assortment.comparison.map((row) => (
                <tr key={row.name}>
                  <td>
                    <strong>{row.name}</strong>
                  </td>
                  <td className="numeric">{money(row.objective)}</td>
                  <td className="numeric">{row.capacityUsed} units</td>
                  <td className="numeric">{row.runtime}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
      <SectionCard title="Assortment Results">
        <div className="table-scroll">
          <table className="data-table plan-table">
            <thead>
              <tr>
                <th>Product</th>
                <th className="numeric">Contribution</th>
                <th className="numeric">Required Capacity</th>
                <th>Selected</th>
              </tr>
            </thead>
            <tbody>
              {assortment.results.map(
                ({
                  product,
                  expectedContribution,
                  requiredCapacity,
                  selected,
                }) => (
                  <tr key={product.id}>
                    <td>
                      <Link to={`/products?product=${product.id}`}>
                        <ProductLabel product={product} />
                      </Link>
                    </td>
                    <td className="numeric">{money(expectedContribution)}</td>
                    <td className="numeric">{requiredCapacity} units</td>
                    <td>
                      <StatusBadge tone={selected ? "green" : "neutral"}>
                        {selected ? "Yes" : "No"}
                      </StatusBadge>
                    </td>
                  </tr>
                ),
              )}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </>
  );
}

export function ReplenishmentTab() {
  const recommendations = getReplenishment();
  const pending = recommendations.filter(
    (product) => product.recommendedOrder > 0,
  ).length;

  return (
    <SectionCard
      title="Replenishment Recommendations"
      subtitle="Saved quantities and policy levels for the retail point"
      action={
        <StatusBadge tone="amber" dot>
          {pending} to review
        </StatusBadge>
      }
    >
      <div className="table-scroll">
        <table className="data-table plan-table">
          <thead>
            <tr>
              <th>Product</th>
              <th className="numeric">Current Stock</th>
              <th className="numeric">
                <abbr title="Reorder point">s</abbr>
              </th>
              <th className="numeric">
                <abbr title="Target stock">S</abbr>
              </th>
              <th className="numeric">Recommended Quantity</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {recommendations.map((product) => (
              <tr key={product.id}>
                <td>
                  <Link to={`/products?product=${product.id}`}>
                    <ProductLabel product={product} />
                  </Link>
                </td>
                <td className="numeric">{product.stock}</td>
                <td className="numeric">{product.reorderPoint}</td>
                <td className="numeric">{product.targetStock}</td>
                <td
                  className={`numeric ${product.recommendedOrder ? "text-blue" : "text-muted"}`}
                >
                  {product.recommendedOrder
                    ? `+${product.recommendedOrder}`
                    : "0"}
                </td>
                <td>
                  <InventoryBadge status={product.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </SectionCard>
  );
}
