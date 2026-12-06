import { useLocale } from "../i18n/locale";
import { AwaitingIntegration, PageHeader } from "../components/common/Ui";

export function AiAnalystPage() {
  const { t } = useLocale();
  return (
    <>
      <PageHeader title={t("analyst")} description={t("analystDescription")} />
      <div className="stack">
        <AwaitingIntegration title={t("analyticQuestions")}>
          {t("analystPending")}
        </AwaitingIntegration>
      </div>
    </>
  );
}
