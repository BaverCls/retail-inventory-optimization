import { Link, useSearchParams } from "react-router-dom";
import { useLocale } from "../i18n/locale";
import { AssortmentTab } from "./AssortmentPage";
import { ForecastPage } from "./ForecastPage";
import { ReplenishmentTab } from "./ReplenishmentPage";
import { ScenariosPage } from "./ScenariosPage";

const tabs = [
  { id: "forecast", label: "forecast", panel: ForecastPage, optional: false },
  { id: "assortment", label: "assortment", panel: AssortmentTab, optional: false },
  { id: "replenishment", label: "replenishment", panel: ReplenishmentTab, optional: false },
  { id: "scenario", label: "scenario", panel: ScenariosPage, optional: true },
] as const;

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
      <div className="page-head">
        <div>
          <h1>{t("planning")}</h1>
          <p>{t("planningDescription")}</p>
        </div>
        <nav className="subnav" aria-label={t("planningNav")}>
          {tabs.map(({ id, label, optional }) => (
            <Link key={id} to={tabUrl(id)} aria-current={id === activeTab.id ? "page" : undefined}>
              {t(label)}{optional && <small>({t("optional")})</small>}
            </Link>
          ))}
        </nav>
      </div>
      <ActivePanel />
    </>
  );
}
