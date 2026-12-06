import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Archive,
  BrainCircuit,
  CalendarDays,
  ChevronDown,
  Database,
  GraduationCap,
  LayoutDashboard,
  Menu,
  SlidersHorizontal,
  UserRound,
  X,
} from "lucide-react";
import { workspace } from "../data/workspace";
import { useResource } from "../data/useResource";
import { useLocale } from "../i18n/locale";

const navigation = [
  { to: "/", label: "overview" as const, icon: LayoutDashboard },
  { to: "/products", label: "products" as const, icon: Database },
  { to: "/planning", label: "planning" as const, icon: SlidersHorizontal },
  { to: "/analyst", label: "analyst" as const, icon: BrainCircuit },
];

export function AppShell() {
  const { t, historicalDate, language, setLanguage } = useLocale();
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();
  const menuButton = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const sidebar = useRef<HTMLElement>(null);
  const overview = useResource("overview", workspace.overview);
  const summary = overview.state.status === "ready" ? overview.state.data : null;
  const hasPeriod = summary?.first_visit_at && summary.last_visit_at;
  const range = hasPeriod
    ? historicalDate(summary.last_visit_at)
    : overview.state.status === "loading" ? t("loadingPeriod") : t("periodUnavailable");

  function closeNavigation() {
    setMenuOpen(false);
    menuButton.current?.focus();
  }

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  useEffect(() => {
    if (!menuOpen) return;
    closeButton.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") closeNavigation();
      if (event.key !== "Tab") return;
      const controls =
        sidebar.current?.querySelectorAll<HTMLElement>("button, a");
      const first = controls?.[0];
      const last = controls?.[controls.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [menuOpen]);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        {t("skipMain")}
      </a>
      {menuOpen && (
        <div className="drawer-backdrop" onClick={closeNavigation} />
      )}
      <aside
        ref={sidebar}
        className={`sidebar ${menuOpen ? "is-open" : ""}`}
        id="app-navigation"
        aria-label={t("appNav")}
      >
        <div className="brand">
          <span className="brand-mark">
            <Archive size={17} aria-hidden="true" />
          </span>
          <span>
            RIOA Core<small>{t("engine")}</small>
          </span>
          <button
            ref={closeButton}
            className="icon-button drawer-close"
            aria-label={t("closeNav")}
            onClick={closeNavigation}
          >
            <X size={20} />
          </button>
        </div>
        <nav className="sidebar-nav" aria-label={t("mainNav")}>
          {navigation.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end
              onClick={() => {
                if (menuOpen) {
                  setMenuOpen(false);
                  document.getElementById("main")?.focus();
                }
              }}
            >
              <Icon size={17} aria-hidden="true" />
              <span>{t(label)}</span>
            </NavLink>
          ))}
        </nav>
        <div className="workspace-card">
          <strong>
            <GraduationCap size={15} aria-hidden="true" /> {t("research")}
          </strong>
          <p>{t("singlePoint")}</p>
        </div>
      </aside>
      <div className="app-workspace">
        <header className="topbar">
          <button
            ref={menuButton}
            className="icon-button menu-toggle"
            aria-label={t("openNav")}
            aria-expanded={menuOpen}
            aria-controls="app-navigation"
            onClick={() => setMenuOpen(true)}
          >
            <Menu size={21} />
          </button>
          <div className="topbar-context">
            <strong>{t("headerTitle")}</strong>
            <small>
              {t("headerDescription")}
            </small>
          </div>
          <span className="retail-chip">
            <span className="status-dot" />
            {summary && summary.visit_count ? t("machine", { id: summary.pos_id }) : t("workspace")}
          </span>
          <div className="topbar-controls">
            <select className="language-select" aria-label={t("language")} value={language}
              onChange={(event) => setLanguage(event.target.value === "tr" ? "tr" : "en")}>
              <option value="en" lang="en">EN</option>
              <option value="tr" lang="tr">TR</option>
            </select>
            <details className="reporting-period">
              <summary aria-label={t("reportDates")}>
                <CalendarDays size={14} /> {range} <ChevronDown size={13} />
              </summary>
              <div className="period-details">
                <strong>
                  {hasPeriod
                    ? historicalDate(summary.first_visit_at) + " – " + historicalDate(summary.last_visit_at)
                    : range}
                </strong>
                <small>{t("historicalPeriod")}</small>
              </div>
            </details>
            <span className="profile-mark" aria-hidden="true">
              <UserRound size={16} />
            </span>
          </div>
        </header>
        <main id="main" tabIndex={-1}>
          <Outlet context={overview} />
        </main>
      </div>
    </div>
  );
}
