import type { ReactNode } from "react";
import { useLocale } from "../../i18n/locale";
import type { Values } from "../../utils/chart";
import { LineChart } from "./LineChart";

export interface ModelSeries {
  id: string;
  label: string;
  values: Values;
  /** Score shown beside the model name. */
  score: string;
  note?: string;
}

/** Recorded sales against every model, with one model highlighted. The tooltip lists them all. */
export function ModelChart({ weeks, actual, actualLabel, models, selected, onSelect, label, marker, scoreLabel }: {
  weeks: readonly string[];
  actual: Values;
  actualLabel: string;
  models: readonly ModelSeries[];
  selected: string;
  onSelect: (id: string) => void;
  label: string;
  marker?: { index: number; content: ReactNode };
  scoreLabel: string;
}) {
  const { t, metric, rounded } = useLocale();
  const order = [...models.filter(({ id }) => id !== selected), ...models.filter(({ id }) => id === selected)];
  const color = (id: string) => id === selected ? "var(--teal)" : "#c3cfcc";
  return (
    <div className="columns">
      <div className="chart-side">
        <LineChart weeks={weeks} label={label} marker={marker}
          format={(value) => t("unitsValue", { count: Number.isInteger(value) ? metric(value) : rounded(value, 1) })}
          series={[
            ...order.map((item) => ({
              key: item.id, label: item.label, values: item.values, color: color(item.id), width: item.id === selected ? 3 : 1.5,
            })),
            { key: "actual", label: actualLabel, values: actual, color: "var(--ink)", width: 2.5 },
          ]} />
      </div>
      <div>
        <div className="model-list" role="group" aria-label={t("highlightModel")}>
          <div><i style={{ background: "var(--ink)" }} />{actualLabel}</div>
          {models.map((item) => (
            <button type="button" key={item.id} aria-pressed={item.id === selected} onClick={() => onSelect(item.id)}>
              <i style={{ background: color(item.id) }} />
              <span>{item.label}{item.note && <small className="sub">{item.note}</small>}</span>{item.score}
            </button>
          ))}
        </div>
        <p className="small">{scoreLabel} {t("highlightHint")}</p>
      </div>
    </div>
  );
}
