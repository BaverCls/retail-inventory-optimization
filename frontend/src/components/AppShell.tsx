import { useEffect } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useResource } from "../data/useResource";
import { workspace } from "../data/workspace";
import { useLocale } from "../i18n/locale";

const navigation = [
  { to: "/", label: "overview" },
  { to: "/products", label: "products" },
  { to: "/planning", label: "planning" },
  { to: "/analyst", label: "analyst" },
] as const;

export function AppShell() {
  const { t, historicalDate, language, setLanguage } = useLocale();
  const { pathname } = useLocation();
  const overview = useResource("overview", workspace.overview);
  const summary = overview.state.status === "ready" ? overview.state.data : null;

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="shell">
      <a className="skip-link" href="#main">{t("skipMain")}</a>
      <header className="topbar">
        <strong>RIOA</strong>
        <nav aria-label={t("mainNav")}>
          {navigation.map(({ to, label }) => <NavLink key={to} to={to} end>{t(label)}</NavLink>)}
        </nav>
        <button type="button" className="language" aria-label={t("switchLanguage")}
          onClick={() => setLanguage(language === "tr" ? "en" : "tr")}>
          {language === "tr" ? <><b>TR</b> / EN</> : <>TR / <b>EN</b></>}
        </button>
      </header>
      <main id="main" tabIndex={-1}>
        <Outlet context={overview} />
      </main>
      <footer className="footer">
        <span>{t("headerTitle")}. {t("singlePoint")}.</span>
        <span>
          {summary && summary.visit_count ? t("machine", { id: summary.pos_id }) : t("workspace")}
          {", "}
          {summary?.first_visit_at && summary.last_visit_at
            ? historicalDate(summary.first_visit_at) + " – " + historicalDate(summary.last_visit_at)
            : t(overview.state.status === "loading" ? "loadingPeriod" : "periodUnavailable")}
        </span>
      </footer>
    </div>
  );
}
