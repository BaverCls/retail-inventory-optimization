import { Coffee, CupSoda, Milk, Cookie, Wheat, Package } from "lucide-react";
import type { Product, InventoryStatus, Tone } from "../../types/viewModels";
import { StatusBadge } from "./Ui";

export const inventoryTone: Record<InventoryStatus, Tone> = {
  Healthy: "green",
  "Low Stock": "amber",
  Critical: "red",
  Excess: "blue",
};

export function ProductGlyph({ category }: { category: string }) {
  const Icon =
    (
      {
        "Coffee & Tea": Coffee,
        Beverages: CupSoda,
        "Dairy & Alt": Milk,
        Snacks: Cookie,
        Bakery: Wheat,
      } as Record<string, typeof Coffee>
    )[category] ?? Package;
  return (
    <span className="product-glyph">
      <Icon size={19} aria-hidden="true" />
    </span>
  );
}

export function ProductLabel({
  product,
  compact = false,
}: {
  product: Product;
  compact?: boolean;
}) {
  return (
    <span className="product-label">
      {!compact && <ProductGlyph category={product.category} />}
      <span>
        <span className="product-name">{product.name}</span>
        <span className="product-id">
          {product.id}
          {!compact && ` · ${product.sku}`}
        </span>
      </span>
    </span>
  );
}

export function InventoryBadge({ status }: { status: InventoryStatus }) {
  return (
    <StatusBadge tone={inventoryTone[status]} dot>
      {status}
    </StatusBadge>
  );
}
