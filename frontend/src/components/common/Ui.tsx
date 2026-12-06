import { useLocale } from "../../i18n/locale";
import type { ReactNode } from "react";
import type { Tone } from "../../types/viewModels";
import type { Resource } from "../../data/useResource";

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: string;
  description: string;
  actions?: ReactNode;
}) {
  return (
    <div className="page-header">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        <p className="page-description">{description}</p>
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </div>
  );
}

export function SectionCard({
  title,
  subtitle,
  action,
  children,
  className = "",
}: {
  title?: ReactNode;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`section-card ${className}`}>
      {(title || action) && (
        <div className="section-heading">
          <div>
            <h2>{title}</h2>
            {subtitle && <p className="section-subtitle">{subtitle}</p>}
          </div>
          {action && <div className="section-action">{action}</div>}
        </div>
      )}
      <div className="section-body">{children}</div>
    </section>
  );
}

export function StatusBadge({
  children,
  tone = "neutral",
  dot = false,
}: {
  children: ReactNode;
  tone?: Tone;
  dot?: boolean;
}) {
  return (
    <span className={`badge badge-${tone}`}>
      {dot && <span className="status-dot" />}
      {children}
    </span>
  );
}

export function KpiCard({
  label,
  value,
  detail,
  badge,
  tone = "blue",
  icon,
}: {
  label: string;
  value: ReactNode;
  detail?: ReactNode;
  badge?: ReactNode;
  tone?: Tone;
  icon?: ReactNode;
}) {
  return (
    <section className={`kpi-card kpi-${tone}`}>
      <div className="kpi-top">
        <h2>{label}</h2>
        {icon && <span className={`icon-tile icon-${tone}`}>{icon}</span>}
      </div>
      <div className="kpi-value">{value}</div>
      {(detail || badge) && (
        <div className="kpi-bottom">
          {badge}
          {detail && <span className="kpi-detail">{detail}</span>}
        </div>
      )}
    </section>
  );
}

export function EmptyState({ children }: { children: ReactNode }) {
  return (
    <p className="empty-state" role="status">
      {children}
    </p>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <p className="notice" role="status">
      {children}
    </p>
  );
}

export function LoadState({
  resource, loading, missing,
}: {
  resource: Resource<unknown>;
  loading: string;
  missing?: string;
}) {
  const { t } = useLocale();
  const { state, retry } = resource;
  if (state.status === "loading") return <Notice>{loading}</Notice>;
  if (state.status !== "error") return null;
  if (state.notFound && missing) return <EmptyState>{missing}</EmptyState>;
  return (
    <div className="notice load-error" role="alert">
      <span>{t(state.message)}</span>
      <button type="button" className="btn btn-ghost" onClick={retry}>{t("retry")}</button>
    </div>
  );
}

export function AwaitingIntegration({ title, children }: { title: string; children: ReactNode }) {
  const { t } = useLocale();
  return (
    <SectionCard title={title} action={<StatusBadge tone="amber">{t("awaiting")}</StatusBadge>}>
      <EmptyState>{children}</EmptyState>
    </SectionCard>
  );
}
