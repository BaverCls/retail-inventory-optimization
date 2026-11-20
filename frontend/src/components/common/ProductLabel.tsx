import { Coffee, CupSoda, Milk, Cookie, Wheat, Package } from "lucide-react";
import type { Product, InventoryStatus, Tone } from "../../types/viewModels";
import { StatusBadge } from "./Ui";

const inventoryTone: Record<InventoryStatus, Tone> = {
  Healthy: "green",
  "Low Stock": "amber",
  Empty: "red",
};

const categoryIcons: Record<string, typeof Coffee> = {
  "Coffee & Tea": Coffee,
  Beverages: CupSoda,
  "Dairy & Alt": Milk,
  Snacks: Cookie,
  Bakery: Wheat,
};

export function ProductLabel({
  product,
  secondary = product.id,
}: {
  product: Product;
  secondary?: string;
}) {
  const Icon = categoryIcons[product.category] ?? Package;
  return (
    <span className="product-label">
      <span className="product-glyph">
        <Icon size={16} aria-hidden="true" />
      </span>
      <span>
        <span className="product-name">{product.name}</span>
        {secondary && <span className="product-id">{secondary}</span>}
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
