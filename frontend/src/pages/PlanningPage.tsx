import { useLocale } from "../i18n/locale";
import {
  ChartNoAxesCombined,
  ClipboardCheck,
  FlaskConical,
  PackageOpen,
} from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { PageHeader, StatusBadge } from "../components/common/Ui";
import { ForecastPage } from "./ForecastPage";
import { AssortmentTab, ReplenishmentTab } from "./PlanningResults";
import { ScenariosPage } from "./ScenariosPage";

const tabs = [
  {
    id: "forecast",
    label: "forecast" as const,
    icon: ChartNoAxesCombined,
    panel: ForecastPage,
  },
  {
    id: "assortment",
    label: "assortment" as const,
    icon: ClipboardCheck,
    panel: AssortmentTab,
  },
  {
    id: "replenishment",
    label: "replenishment" as const,
    icon: PackageOpen,
    panel: ReplenishmentTab,
  },
  {
    id: "scenario",
    label: "scenario" as const,
    icon: FlaskConical,
    panel: ScenariosPage,
    optional: true,
  },
];

export function PlanningPage() {
  const { t } = useLocale();
  const [params] = useSearchParams();
  const activeTab = tabs.find((tab) => tab.id === params.get("tab")) ?? tabs[0];
  const ActivePanel = activeTab.panel;

  function tabUrl(id: string) {
    const next = new URLSearchParams(params);
    if (id !== activeTab.id) {
      // Run IDs and group names belong to the current tab's result set.
      next.delete("run");
      next.delete("group");
    }
    next.set("tab", id);
    return { search: next.toString() };
  }

  return (
    <>
      <PageHeader
        title={t("planning")}
        description={t("planningDescription")}
      />
      <nav className="planning-tabs" aria-label={t("planningNav")}>
        {tabs.map(({ id, label, icon: Icon, optional }) => (
          <Link
            key={id}
            to={tabUrl(id)}
            aria-current={id === activeTab.id ? "page" : undefined}
            className={optional ? "optional-tab" : undefined}
          >
            <Icon size={17} aria-hidden="true" />
            {t(label)}
            {optional && <StatusBadge>{t("optional")}</StatusBadge>}
          </Link>
        ))}
      </nav>
      <div className="stack">
        <ActivePanel />
      </div>
    </>
  );
}
