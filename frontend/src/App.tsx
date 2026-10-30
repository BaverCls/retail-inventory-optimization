import { Route, Routes } from "react-router-dom";
import { lazy, Suspense } from "react";

import { AppShell } from "./components/AppShell";
import { NotFoundPage } from "./pages/NotFoundPage";

const OverviewPage = lazy(() =>
  import("./pages/OverviewPage").then((module) => ({
    default: module.OverviewPage,
  })),
);
const ProductsPage = lazy(() =>
  import("./pages/ProductsPage").then((module) => ({
    default: module.ProductsPage,
  })),
);
const ForecastPage = lazy(() =>
  import("./pages/ForecastPage").then((module) => ({
    default: module.ForecastPage,
  })),
);
const PlanningPage = lazy(() =>
  import("./pages/PlanningPage").then((module) => ({
    default: module.PlanningPage,
  })),
);
const ScenariosPage = lazy(() =>
  import("./pages/ScenariosPage").then((module) => ({
    default: module.ScenariosPage,
  })),
);
const AiAnalystPage = lazy(() =>
  import("./pages/AiAnalystPage").then((module) => ({
    default: module.AiAnalystPage,
  })),
);

function screen(Page: typeof OverviewPage) {
  return (
    <Suspense
      fallback={
        <p className="notice" role="status">
          Loading workspace…
        </p>
      }
    >
      <Page />
    </Suspense>
  );
}

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={screen(OverviewPage)} />
        <Route path="products" element={screen(ProductsPage)} />
        <Route path="forecast" element={screen(ForecastPage)} />
        <Route path="planning" element={screen(PlanningPage)} />
        <Route path="scenarios" element={screen(ScenariosPage)} />
        <Route path="ai-analyst" element={screen(AiAnalystPage)} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
