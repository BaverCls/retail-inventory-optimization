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
import { getReportingContext } from "../data/workspace";

const navigation = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/products", label: "Products & Data", icon: Database },
  { to: "/planning", label: "Planning", icon: SlidersHorizontal },
  { to: "/analyst", label: "AI Analyst", icon: BrainCircuit },
];

export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();
  const menuButton = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const sidebar = useRef<HTMLElement>(null);
  const { range, dates, retailPoint } = getReportingContext();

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
        Skip to content
      </a>
      {menuOpen && (
        <div className="drawer-backdrop" onClick={closeNavigation} />
      )}
      <aside
        ref={sidebar}
        className={`sidebar ${menuOpen ? "is-open" : ""}`}
        id="app-navigation"
        aria-label="Application navigation"
      >
        <div className="brand">
          <span className="brand-mark">
            <Archive size={17} aria-hidden="true" />
          </span>
          <span>
            RIOA Core<small>DSS Decision Engine</small>
          </span>
          <button
            ref={closeButton}
            className="icon-button drawer-close"
            aria-label="Close navigation"
            onClick={closeNavigation}
          >
            <X size={20} />
          </button>
        </div>
        <nav className="sidebar-nav" aria-label="Main navigation">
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
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="workspace-card">
          <strong>
            <GraduationCap size={15} aria-hidden="true" /> Research Prototype
          </strong>
          <p>Academic prototype · Single retail point</p>
        </div>
      </aside>
      <div className="app-workspace">
        <header className="topbar">
          <button
            ref={menuButton}
            className="icon-button menu-toggle"
            aria-label="Open navigation"
            aria-expanded={menuOpen}
            aria-controls="app-navigation"
            onClick={() => setMenuOpen(true)}
          >
            <Menu size={21} />
          </button>
          <div className="topbar-context">
            <strong>Retail Inventory Optimization &amp; Analytics</strong>
            <small>
              Decision Support System · Shelf-Constrained Retail Point
            </small>
          </div>
          <span className="retail-chip">
            <span className="status-dot" />
            {retailPoint}
          </span>
          <div className="topbar-controls">
            <details className="reporting-period">
              <summary aria-label="Reporting date range">
                <CalendarDays size={14} /> {range} <ChevronDown size={13} />
              </summary>
              <div className="period-details">
                <strong>{dates}</strong>
                <small>Saved mock reporting period</small>
              </div>
            </details>
            <span className="profile-mark" aria-hidden="true">
              <UserRound size={16} />
            </span>
          </div>
        </header>
        <main id="main" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
