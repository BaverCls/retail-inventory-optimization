import { BackendHealth } from '../components/BackendHealth';
import { PlaceholderPage } from '../components/PlaceholderPage';

export function OverviewPage() {
  return (
    <PlaceholderPage title="Overview" owner="CENG-1">
      <p>Shared dashboard and reporting area. Dataset and reporting requirements: TBD.</p>
      <BackendHealth />
      <p className="muted">Health checks process liveness only. Analytical modules are not integrated.</p>
    </PlaceholderPage>
  );
}
