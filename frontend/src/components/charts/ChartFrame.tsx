import type { ReactNode } from "react";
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
  return (
    <div
      className="chart-frame"
      style={{ height }}
      role="group"
      aria-label={label}
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        {children}
      </ResponsiveContainer>
    </div>
  );
}
