import { useLocale } from "../../i18n/locale";
import { Coffee, CupSoda, Milk, Cookie, Wheat, Package } from "lucide-react";
import type { Product } from "../../types/viewModels";
import { StatusBadge } from "./Ui";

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
  product: Pick<Product, "id" | "name"> & { category?: string };
  secondary?: string;
}) {
  const Icon = categoryIcons[product.category ?? ""] ?? Package;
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

export function VisitBadge({ present }: { present?: boolean }) {
  const { t } = useLocale();
  return (
    <StatusBadge tone={present ? "green" : "neutral"} dot>
      {present === undefined ? t("unavailable") : present ? t("atFinal") : t("historicalOnly")}
    </StatusBadge>
  );
}
