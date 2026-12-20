import { Link } from "react-router-dom";
import { useLocale } from "../i18n/locale";

export function NotFoundPage() {
  const { t } = useLocale();
  return (
    <section className="page-head">
      <div>
        <h1>{t("pageMissing")}</h1>
        <Link className="text-button" to="/">{t("backOverview")}</Link>
      </div>
    </section>
  );
}
