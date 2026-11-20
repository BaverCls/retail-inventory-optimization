import { lazy, Suspense, type ComponentType } from "react";
import { Navigate, Route, Routes, useSearchParams } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { NotFoundPage } from "./pages/NotFoundPage";

const OverviewPage = lazy(() =>
  import("./pages/OverviewPage").then(({ OverviewPage }) => ({
    default: OverviewPage,
  })),
);
const ProductsPage = lazy(() =>
  import("./pages/ProductsPage").then(({ ProductsPage }) => ({
    default: ProductsPage,
  })),
);
const PlanningPage = lazy(() =>
  import("./pages/PlanningPage").then(({ PlanningPage }) => ({
    default: PlanningPage,
  })),
);
const AiAnalystPage = lazy(() =>
  import("./pages/AiAnalystPage").then(({ AiAnalystPage }) => ({
    default: AiAnalystPage,
  })),
);

function screen(Page: ComponentType) {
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

function PlanningRedirect({ tab }: { tab: string }) {
  const [params] = useSearchParams();
  const next = new URLSearchParams(params);
  next.set("tab", tab);
  return (
    <Navigate to={{ pathname: "/planning", search: next.toString() }} replace />
  );
}

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={screen(OverviewPage)} />
        <Route path="products" element={screen(ProductsPage)} />
        <Route path="planning" element={screen(PlanningPage)} />
        <Route path="analyst" element={screen(AiAnalystPage)} />
        <Route path="forecast" element={<PlanningRedirect tab="forecast" />} />
        <Route path="scenarios" element={<PlanningRedirect tab="scenario" />} />
        <Route path="ai-analyst" element={<Navigate to="/analyst" replace />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
