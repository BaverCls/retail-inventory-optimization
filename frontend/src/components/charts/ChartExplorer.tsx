import { useId, useState, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, Download, Table2 } from "lucide-react";
import { downloadCsv } from "../../utils/export";
import {
  chartPointIndex,
  formatChartValue,
  toggleChartSeries,
  type ChartDatum,
  type InspectSeries,
} from "../../utils/chartInspection";
import "./chartExplorer.css";

export interface ChartInspection {
  selectedIndex: number;
  selectedPoint: ChartDatum;
  selectedLabel: string;
  isVisible: (key: string) => boolean;
  selectIndex: (index: number) => void;
  onChartClick: (event: {
    activeTooltipIndex?: string | number | null;
  }) => void;
}

/** Exact values stay available to mouse, touch and keyboard users after leaving a chart. */
export function ChartExplorer({
  data,
  series,
  title,
  pointLabel = "Data point",
  initialIndex,
  selectedIndex: controlledIndex,
  onSelect,
  exportName,
  children,
}: {
  data: readonly ChartDatum[];
  series: readonly InspectSeries[];
  title: string;
  pointLabel?: string;
  initialIndex?: number;
  selectedIndex?: number;
  onSelect?: (index: number) => void;
  exportName?: string;
  children: (inspection: ChartInspection) => ReactNode;
}) {
  const id = useId();
  const [selection, setSelection] = useState(
    data[initialIndex ?? data.length - 1]?.label ?? "",
  );
  const [hidden, setHidden] = useState<string[]>([]);
  const [tableOpen, setTableOpen] = useState(false);
  const selectedIndex =
    controlledIndex === undefined
      ? Math.max(
          0,
          data.findIndex((point) => point.label === selection),
        )
      : Math.max(0, Math.min(controlledIndex, data.length - 1));
  const selectedPoint = data[selectedIndex];
  const visible = series.filter((item) => !hidden.includes(item.key));
  const selectIndex = (index: number) => {
    if (data[index]) {
      setSelection(data[index].label);
      onSelect?.(index);
    }
  };
  if (!selectedPoint)
    return (
      <p className="empty-state">No values are available for this view.</p>
    );
  const inspection: ChartInspection = {
    selectedIndex,
    selectedPoint,
    selectedLabel: selectedPoint.label,
    isVisible: (key) => !hidden.includes(key),
    selectIndex,
    onChartClick: (event) => {
      const index = chartPointIndex(event, data.length);
      if (index !== null) selectIndex(index);
    },
  };

  function toggleSeries(key: string) {
    const next = toggleChartSeries(
      visible.map((item) => item.key),
      key,
    );
    setHidden(
      series.filter((item) => !next.includes(item.key)).map((item) => item.key),
    );
  }
  function exportValues() {
    downloadCsv(
      exportName ?? "chart-values.csv",
      [pointLabel, ...visible.map((item) => item.label)],
      data.map((point) => [
        point.label,
        ...visible.map((item) => formatChartValue(point[item.key], item)),
      ]),
    );
  }

  return (
    <div
      className="chart-explorer"
      role="group"
      aria-label={`${title} data explorer`}
    >
      <div className="chart-explorer-toolbar">
        {series.length > 1 && (
          <div
            className="chart-series-controls"
            role="group"
            aria-label={`${title} visible series`}
          >
            {series.map((item) => (
              <button
                key={item.key}
                type="button"
                className={`chart-series-button ${hidden.includes(item.key) ? "is-hidden" : ""}`}
                aria-pressed={!hidden.includes(item.key)}
                disabled={visible.length === 1 && !hidden.includes(item.key)}
                onClick={() => toggleSeries(item.key)}
                title={`${hidden.includes(item.key) ? "Show" : "Hide"} ${item.label}`}
              >
                <i style={{ background: item.color }} aria-hidden="true" />
                {item.label}
              </button>
            ))}
          </div>
        )}
        <button
          type="button"
          className="chart-table-toggle"
          aria-expanded={tableOpen}
          aria-controls={`${id}-table`}
          onClick={() => setTableOpen((value) => !value)}
        >
          <Table2 size={13} aria-hidden="true" />
          {tableOpen ? "Hide values" : "View values"}
        </button>
      </div>
      {children(inspection)}
      <div className="chart-point-inspector">
        <div className="chart-point-navigation">
          <label htmlFor={`${id}-point`}>{pointLabel}</label>
          <div className="chart-point-controls">
            <button
              type="button"
              className="icon-button"
              aria-label={`Previous ${pointLabel.toLowerCase()}`}
              disabled={selectedIndex === 0}
              onClick={() => selectIndex(selectedIndex - 1)}
            >
              <ChevronLeft size={15} />
            </button>
            <select
              id={`${id}-point`}
              aria-label={`${title} ${pointLabel.toLowerCase()}`}
              value={selectedPoint.label}
              onChange={(event) =>
                selectIndex(
                  data.findIndex((point) => point.label === event.target.value),
                )
              }
            >
              {data.map((point) => (
                <option key={point.label} value={point.label}>
                  {point.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="icon-button"
              aria-label={`Next ${pointLabel.toLowerCase()}`}
              disabled={selectedIndex === data.length - 1}
              onClick={() => selectIndex(selectedIndex + 1)}
            >
              <ChevronRight size={15} />
            </button>
          </div>
          <span className="chart-point-counter">
            {selectedIndex + 1} / {data.length}
          </span>
        </div>
        <dl
          className="chart-exact-values"
          aria-live="polite"
          aria-atomic="true"
        >
          {visible.map((item) => (
            <div key={item.key}>
              <dt>
                <i style={{ background: item.color }} aria-hidden="true" />
                {item.label}
              </dt>
              <dd>{formatChartValue(selectedPoint[item.key], item)}</dd>
            </div>
          ))}
        </dl>
      </div>
      <p className="chart-inspection-hint">
        Click a chart point to keep its values, or choose{" "}
        {pointLabel.toLowerCase()} above. — means no value is available.
      </p>
      <div
        id={`${id}-table`}
        hidden={!tableOpen}
        className="chart-values-panel"
      >
        <div className="chart-values-heading">
          <strong>{title} · exact values</strong>
          <button type="button" className="text-link" onClick={exportValues}>
            <Download size={12} aria-hidden="true" />
            Export values
          </button>
        </div>
        <div className="table-scroll">
          <table className="data-table chart-values-table">
            <caption className="sr-only">{title}, visible series</caption>
            <thead>
              <tr>
                <th>{pointLabel}</th>
                {visible.map((item) => (
                  <th className="numeric" key={item.key}>
                    {item.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((point, index) => (
                <tr
                  key={point.label}
                  className={index === selectedIndex ? "selected" : ""}
                >
                  <th scope="row">
                    <button
                      type="button"
                      aria-pressed={index === selectedIndex}
                      onClick={() => selectIndex(index)}
                    >
                      {point.label}
                    </button>
                  </th>
                  {visible.map((item) => (
                    <td className="numeric" key={item.key}>
                      {formatChartValue(point[item.key], item)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
