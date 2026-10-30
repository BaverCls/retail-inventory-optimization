import { NavLink, Outlet } from 'react-router-dom';

const navigation = [
  { to: '/', label: 'Overview' },
  { to: '/products', label: 'Products / Inventory' },
  { to: '/forecast', label: 'Forecast' },
  { to: '/planning', label: 'Assortment & Replenishment' },
  { to: '/ai-analyst', label: 'AI Analyst' },
];

export function AppShell() {
  return (
    <>
      <a className="skip-link" href="#main">Skip to content</a>
      <header>
        <p className="app-name">Retail Decision Support</p>
        <p className="muted">Interdisciplinary Project · Initial skeleton</p>
        <nav aria-label="Main navigation">
          {navigation.map(({ to, label }) => (
            <NavLink key={to} to={to} end={to === '/'}>{label}</NavLink>
          ))}
        </nav>
      </header>
      <main id="main" tabIndex={-1}>
        <Outlet />
      </main>
      <footer>Temporary presentation · Final UI pending Google Stitch designs.</footer>
    </>
  );
}
