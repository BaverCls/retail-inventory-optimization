import { useState, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { useLocale } from "../../i18n/locale";
import { axisLimits, linePath, weekTicks, type Values } from "../../utils/chart";

export interface LineSeries {
  key: string;
  label: string;
  values: Values;
  color: string;
  width?: number;
  dashed?: boolean;
}

export function LineChart({ weeks, series, label, height = 330, format, axisFormat, marker }: {
  weeks: readonly string[];
  /** Drawn in order, so the last series lies on top. */
  series: readonly LineSeries[];
  label: string;
  height?: number;
  format: (value: number) => string;
  axisFormat?: (value: number) => string;
  marker?: { index: number; content: ReactNode };
}) {
  const { t, historicalDate, shortDate, rounded } = useLocale();
  const [active, setActive] = useState<number | null>(null);
  const limits = axisLimits(series.map(({ values }) => values));
  const last = weeks.length - 1;
  const left = (index: number) => (last > 0 ? 100 * index / last : 50) + "%";
  const hovered = active !== null && active <= last ? active : null;
  const showAxis = axisFormat ?? ((value: number) => rounded(value, Number.isInteger(value) ? 0 : 1));
  const steps = height < 240 ? 2 : 4;
  const readings = hovered === null ? [] : [...series].reverse().flatMap(({ key, label: name, values, color }) => {
    const value = values[hovered];
    return value == null ? [] : [{
      key, name, color, text: format(value), top: 100 * (limits[1] - value) / (limits[1] - limits[0]) + "%",
    }];
  });

  function move(event: PointerEvent<HTMLDivElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    setActive(Math.max(0, Math.min(last, Math.round((event.clientX - box.left) / box.width * last))));
  }

  function step(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") setActive(null);
    const next = event.key === "ArrowRight" ? (hovered ?? -1) + 1
      : event.key === "ArrowLeft" ? (hovered ?? last + 1) - 1
        : event.key === "Home" ? 0 : event.key === "End" ? last : null;
    if (next === null) return;
    event.preventDefault();
    setActive(Math.max(0, Math.min(last, next)));
  }

  return (
    <div className="chart" style={{ height }}>
      {Array.from({ length: steps + 1 }, (_, i) => (
        <div className="grid" key={i} style={{ top: 100 - 100 * i / steps + "%" }}>
          <span>{showAxis(limits[0] + (limits[1] - limits[0]) * i / steps)}</span>
        </div>
      ))}
      <svg viewBox="0 0 1000 300" preserveAspectRatio="none" aria-hidden="true">
        {series.map((item) => (
          <path key={item.key} d={linePath(item.values, limits)} fill="none" stroke={item.color}
            strokeWidth={item.width ?? 2} strokeDasharray={item.dashed ? "6 5" : undefined}
            vectorEffect="non-scaling-stroke" strokeLinejoin="round" strokeLinecap="round" />
        ))}
      </svg>
      {marker && hovered === null && (
        <div className="marker" style={{ left: left(marker.index) }}><span>{marker.content}</span></div>
      )}
      {weekTicks(weeks).map(({ index, year }) => (
        <span className="tick" key={index} style={{
          left: left(index), transform: `translateX(${index === 0 ? "0" : index > last * 0.93 ? "-100%" : "-50%"})`,
        }}>{year ? weeks[index].slice(0, 4) : shortDate(weeks[index])}</span>
      ))}
      {hovered !== null && (
        <div className="cursor" style={{ left: left(hovered) }}>
          {[...readings].reverse().map(({ key, color, top }) => <i className="dot" key={key} style={{ top, background: color }} />)}
          <div className={hovered > last / 2 ? "tip left" : "tip"}>
            {t("weekOf", { date: historicalDate(weeks[hovered]) })}
            {readings.map(({ key, name, text, color }) => <div key={key}><i style={{ background: color }} /><b>{text}</b> {name}</div>)}
            {!readings.length && <div>{t("noRecord")}</div>}
          </div>
        </div>
      )}
      <div className="surface" tabIndex={0} role="slider" aria-label={label}
        aria-valuemin={0} aria-valuemax={Math.max(0, last)} aria-valuenow={hovered ?? 0}
        aria-valuetext={hovered === null ? t("chartKeys")
          : [historicalDate(weeks[hovered]), ...readings.map(({ name, text }) => name + " " + text)].join(", ")}
        onPointerMove={move} onPointerDown={move} onPointerLeave={() => setActive(null)}
        onKeyDown={step} onBlur={() => setActive(null)} />
    </div>
  );
}

export function ColumnChart({ items, label }: {
  items: { key: string; label: string; value: number; text: string }[];
  label: string;
}) {
  const max = Math.max(...items.map(({ value }) => value), 0) || 1;
  return (
    <div className="table-scroll" tabIndex={0} role="group" aria-label={label}>
      <div className="bars-vertical">
        {items.map((item) => (
          <div key={item.key}>
            <div className="plot">
              <span>{item.text}</span><i style={{ height: 84 * Math.max(0, item.value) / max + "%" }} />
            </div>
            <small>{item.label}</small>
          </div>
        ))}
      </div>
    </div>
  );
}
