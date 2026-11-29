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
    label: "Demand Forecast",
    icon: ChartNoAxesCombined,
    panel: ForecastPage,
  },
  {
    id: "assortment",
    label: "Assortment Optimization",
    icon: ClipboardCheck,
    panel: AssortmentTab,
  },
  {
    id: "replenishment",
    label: "(s,S) Replenishment",
    icon: PackageOpen,
    panel: ReplenishmentTab,
  },
  {
    id: "scenario",
    label: "Scenario Sandbox",
    icon: FlaskConical,
    panel: ScenariosPage,
    optional: true,
  },
];

export function PlanningPage() {
  const [params] = useSearchParams();
  const activeTab = tabs.find((tab) => tab.id === params.get("tab")) ?? tabs[0];
  const ActivePanel = activeTab.panel;

  function tabUrl(id: string) {
    const next = new URLSearchParams(params);
    next.set("tab", id);
    return { search: next.toString() };
  }

  return (
    <>
      <PageHeader
        title="Planning"
        description="Review saved sales forecasts and assortment comparisons for the historical retail point."
      />
      <nav className="planning-tabs" aria-label="Planning views">
        {tabs.map(({ id, label, icon: Icon, optional }) => (
          <Link
            key={id}
            to={tabUrl(id)}
            aria-current={id === activeTab.id ? "page" : undefined}
            className={optional ? "optional-tab" : undefined}
          >
            <Icon size={17} aria-hidden="true" />
            {label}
            {optional && <StatusBadge>Optional</StatusBadge>}
          </Link>
        ))}
      </nav>
      <div className="stack">
        <ActivePanel />
      </div>
    </>
  );
}
