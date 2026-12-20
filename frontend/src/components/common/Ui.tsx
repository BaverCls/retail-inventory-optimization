import type { ReactNode } from "react";
import type { Resource } from "../../data/useResource";
import { useLocale } from "../../i18n/locale";

export function Segments<T extends string | number>({ label, caption, value, options, onChange }: {
  label: string;
  caption?: string;
  value: T;
  options: readonly (readonly [T, string])[];
  onChange: (value: T) => void;
}) {
  return (
    <div className="segments" role="group" aria-label={label}>
      {caption && <span>{caption}</span>}
      {options.map(([id, text]) => (
        <button type="button" key={id} aria-pressed={id === value} onClick={() => onChange(id)}>{text}</button>
      ))}
    </div>
  );
}

export function Select({ label, value, onChange, children, hideLabel = false }: {
  label: string;
  value: string | number;
  onChange: (value: string) => void;
  children: ReactNode;
  hideLabel?: boolean;
}) {
  return (
    <label className="field">
      <span className={hideLabel ? "sr-only" : undefined}>{label}</span>
      <select className="control" value={value} onChange={(event) => onChange(event.target.value)}>{children}</select>
    </label>
  );
}

export interface Figure {
  label: string;
  value: ReactNode;
  detail?: ReactNode;
  /** Saved value before display rounding. */
  exact?: string;
}

export function Figures({ items, compact = false }: { items: Figure[]; compact?: boolean }) {
  return (
    <dl className={compact ? "figures compact" : "figures"}>
      {items.map(({ label, value, detail, exact }) => (
        <div key={label}><dt>{label}</dt><dd><b title={exact}>{value}</b>{detail && <span>{detail}</span>}</dd></div>
      ))}
    </dl>
  );
}

/** A horizontal bar with its value. low and high draw a confidence interval. Positions are 0 to 1. */
export function Bar({ share, value, color = "var(--teal)", low, high, after = false }: {
  share: number;
  value: ReactNode;
  color?: string;
  low?: number;
  high?: number;
  /** Place the value right after the bar's end instead of in a column. */
  after?: boolean;
}) {
  const part = (position: number) => Math.min(1, Math.max(0, position));
  return (
    <div className={after ? "bar after" : "bar"}>
      <span className="track" style={after ? { width: 78 * part(share) + "%" } : undefined}>
        <i style={{ width: after ? "100%" : 100 * part(share) + "%", background: color }} />
        {low !== undefined && high !== undefined && high > low
          && <i className="ci" style={{ left: 100 * part(low) + "%", width: 100 * (part(high) - part(low)) + "%" }} />}
      </span>
      <b>{value}</b>
    </div>
  );
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <p className="empty-state" role="status">{children}</p>;
}

export function Notice({ children }: { children: ReactNode }) {
  return <p className="notice muted" role="status">{children}</p>;
}

export function LoadState({ resource, loading, missing, unavailable }: {
  resource: Resource<unknown>;
  loading: string;
  missing?: string;
  /** Replaces the database message where a 503 has another cause. */
  unavailable?: string;
}) {
  const { t } = useLocale();
  const { state, retry } = resource;
  if (state.status === "loading") return <Notice>{loading}</Notice>;
  if (state.status !== "error") return null;
  if (state.notFound && missing) return <EmptyState>{missing}</EmptyState>;
  return (
    <div className="notice load-error" role="alert">
      <span>{unavailable && state.message === "errorDatabase" ? unavailable : t(state.message)}</span>
      <button type="button" className="text-button" onClick={retry}>{t("retry")}</button>
    </div>
  );
}
