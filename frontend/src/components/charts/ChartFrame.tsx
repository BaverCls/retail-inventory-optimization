import { Fragment, useState, type ReactNode } from "react";
import { ResponsiveContainer } from "recharts";

export const chartColors = {
  blue: "#0755d7",
  green: "#148149",
  amber: "#dc8500",
  red: "#c92d35",
  slate: "#59687e",
  pale: "#d5e3ff",
};
export const chartTooltipStyle = {
  border: "1px solid #e4e9f2",
  borderRadius: 8,
  color: "#14253d",
  fontSize: 12,
  boxShadow: "0 4px 16px #14253d10",
};

export function ChartFrame({
  children,
  height = 260,
  label,
}: {
  children: ReactNode;
  height?: number;
  label: string;
}) {
  const [size, setSize] = useState("");
  return (
    <div
      className="chart-frame"
      style={{ height }}
      role="group"
      aria-label={label}
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}
        onResize={(width, height) => setSize(Math.round(width) + ":" + Math.round(height))}>
        {/* A tooltip's saved chart coordinates are invalid after a resize. */}
        <Fragment key={size}>{children}</Fragment>
      </ResponsiveContainer>
    </div>
  );
}
