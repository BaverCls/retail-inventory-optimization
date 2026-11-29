import { AwaitingIntegration, PageHeader } from "../components/common/Ui";

export function AiAnalystPage() {
  return (
    <>
      <PageHeader title="AI Analyst" description="Read-only analysis of retail data and saved planning results." />
      <div className="stack">
        <AwaitingIntegration title="Analytical Questions">
          The AI Analyst awaits CENG-2’s integration of the analytical service.
        </AwaitingIntegration>
      </div>
    </>
  );
}
