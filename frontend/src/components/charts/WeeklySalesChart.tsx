import { Area, AreaChart, CartesianGrid, Tooltip, XAxis, YAxis } from "recharts";
import type { WeeklySales } from "../../api/types";
import { useLocale } from "../../i18n/locale";
import { salesTimeline } from "../../utils/retailPresentation";
import { ChartFrame, chartColors, chartTooltipStyle } from "./ChartFrame";

export function WeeklySalesChart({
  weekly, height = 232, label,
}: {
  weekly: WeeklySales[];
  height?: number;
  label: string;
}) {
  const { t, historicalDate, metric, number } = useLocale();
  return (
    <ChartFrame height={height} label={label}>
      <AreaChart data={salesTimeline(weekly)} margin={{ left: 0, right: 18, top: 8, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke="#e9effb" />
        <XAxis
          dataKey="week" axisLine={false} tickLine={false} height={28}
          tickMargin={8} minTickGap={25} tickFormatter={historicalDate}
        />
        <YAxis width={42} axisLine={false} tickLine={false} allowDecimals={false} tickFormatter={number} />
        <Tooltip contentStyle={chartTooltipStyle} isAnimationActive={false}
          labelFormatter={(week) => historicalDate(String(week))}
          formatter={(value) => metric(typeof value === "number" ? value : null)} />
        <Area
          dataKey="units" name={t("unitsSold")} stroke={chartColors.blue} strokeWidth={2.5}
          fill="#eaf1ff" dot={weekly.length < 2} connectNulls={false} isAnimationActive={false}
        />
      </AreaChart>
    </ChartFrame>
  );
}
