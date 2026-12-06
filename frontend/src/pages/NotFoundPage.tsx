import { useLocale } from "../i18n/locale";
import { Link } from 'react-router-dom';

export function NotFoundPage() {
  const { t } = useLocale();
  return (
    <section>
      <h1>{t("pageMissing")}</h1>
      <Link to="/">{t("backOverview")}</Link>
    </section>
  );
}
