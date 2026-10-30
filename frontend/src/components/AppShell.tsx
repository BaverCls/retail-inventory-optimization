import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  ArrowUpRight,
  CalendarDays,
  ChartNoAxesCombined,
  ChartColumn,
  LayoutDashboard,
  Menu,
  Package,
  PanelsTopLeft,
  RefreshCw,
  SlidersHorizontal,
  Store,
  X,
} from "lucide-react";

const navigation = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/products", label: "Products & Inventory", icon: Package },
  { to: "/forecast", label: "Forecast", icon: ChartNoAxesCombined },
  { to: "/planning", label: "Assortment & Replenishment", icon: PanelsTopLeft },
  { to: "/scenarios", label: "Scenario Analysis", icon: SlidersHorizontal },
  { to: "/ai-analyst", label: "AI Analyst", icon: ChartColumn },
];

export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [message, setMessage] = useState("");
  const location = useLocation();
  const menuButton = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    setMenuOpen(false);
    setMessage("");
    window.scrollTo(0, 0);
  }, [location.pathname]);
  useEffect(() => {
    if (!menuOpen) return;
    closeButton.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        menuButton.current?.focus();
      }
      if (event.key === "Tab") {
        const controls = document.querySelectorAll<HTMLElement>(
          ".sidebar button, .sidebar a",
        );
        const first = controls[0];
        const last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last?.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first?.focus();
        }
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
        <div
          className="drawer-backdrop"
          onClick={() => {
            setMenuOpen(false);
            menuButton.current?.focus();
          }}
        />
      )}
      <aside
        className={`sidebar ${menuOpen ? "is-open" : ""}`}
        id="app-navigation"
        aria-label="Application navigation"
      >
        <div className="brand">
          <span className="brand-mark">
            <ChartNoAxesCombined size={23} aria-hidden="true" />
          </span>
          <span>
            Retail Inventory<small>Optimization & Analytics</small>
          </span>
          <button
            ref={closeButton}
            className="icon-button drawer-close"
            aria-label="Close navigation"
            onClick={() => {
              setMenuOpen(false);
              menuButton.current?.focus();
            }}
          >
            <X size={20} />
          </button>
        </div>
        <nav className="sidebar-nav" aria-label="Main navigation">
          {navigation.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              onClick={() => setMenuOpen(false)}
            >
              <Icon size={18} aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="workspace-card">
          <div>
            <span>Environment</span>
            <span className="workspace-tag">Prototype</span>
          </div>
          <strong>Decision Support System</strong>
          <p>
            <span className="status-dot" />
            Academic project · Demo workspace
            <ArrowUpRight size={12} aria-hidden="true" />
          </p>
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
            <strong>Retail Inventory Optimization</strong>
            <span>/</span>
            <span>Decision Support System</span>
          </div>
          <div className="topbar-controls">
            <div className="context-chip period-chip">
              <CalendarDays size={17} aria-hidden="true" />
              <span>
                Analysis period<small>Oct 1 – Oct 31, 2024</small>
              </span>
            </div>
            <div className="context-chip capacity-chip">
              <Store size={17} aria-hidden="true" />
              <span>
                Retail Point A<small>Shelf capacity: 450 units</small>
              </span>
            </div>
            <button
              className="btn btn-primary refresh-button"
              title="Check the loaded snapshot without clearing your selections"
              onClick={() => {
                setMessage("Demo data unchanged. Selections preserved.");
              }}
            >
              <RefreshCw size={15} aria-hidden="true" />
              <span>Refresh Data</span>
            </button>
          </div>
        </header>
        <main id="main" tabIndex={-1}>
          <div className="refresh-status" role="status">
            {message}
          </div>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
