import { Route, Routes } from 'react-router-dom';

import { AppShell } from './components/AppShell';
import { AiAnalystPage } from './pages/AiAnalystPage';
import { ForecastPage } from './pages/ForecastPage';
import { NotFoundPage } from './pages/NotFoundPage';
import { OverviewPage } from './pages/OverviewPage';
import { PlanningPage } from './pages/PlanningPage';
import { ProductsPage } from './pages/ProductsPage';

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<OverviewPage />} />
        <Route path="products" element={<ProductsPage />} />
        <Route path="forecast" element={<ForecastPage />} />
        <Route path="planning" element={<PlanningPage />} />
        <Route path="ai-analyst" element={<AiAnalystPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
