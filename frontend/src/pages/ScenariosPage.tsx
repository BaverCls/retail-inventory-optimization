import { useLocale } from "../i18n/locale";
import { AwaitingIntegration } from "../components/common/Ui";

export function ScenariosPage() {
  const { t } = useLocale();
  return <AwaitingIntegration title={t("scenario")}>
    {t("scenarioPending")}
  </AwaitingIntegration>;
}
