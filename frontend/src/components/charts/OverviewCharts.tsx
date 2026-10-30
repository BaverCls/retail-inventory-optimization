import {
  Area,
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartFrame, chartColors, chartTooltipStyle } from "./ChartFrame";
import type { ChartPoint } from "../../types/viewModels";
import { ChartExplorer } from "./ChartExplorer";
export function SalesTrendChart({ data }: { data: ChartPoint[] }) {
  return (
    <ChartExplorer
      data={data}
      title="Sales trend"
      pointLabel="Date"
      exportName="sales-trend-values.csv"
      series={[
        {
          key: "actual",
          label: "Actual sales",
          color: chartColors.blue,
          unit: "₺",
        },
        {
          key: "average",
          label: "Moving average",
          color: chartColors.green,
          unit: "₺",
        },
        {
          key: "previous",
          label: "Previous period",
          color: "#92a1b8",
          unit: "₺",
        },
      ]}
    >
      {({ selectedLabel, isVisible, onChartClick }) => (
        <ChartFrame
          height={244}
          label="Sales trend comparing actual sales, moving average and previous period"
        >
          <ComposedChart
            data={data}
            accessibilityLayer
            onClick={onChartClick}
            margin={{ top: 14, right: 8, bottom: 0, left: -16 }}
          >
            <CartesianGrid vertical={false} />
            <XAxis
              dataKey="label"
              axisLine={false}
              tickLine={false}
              minTickGap={40}
              tickMargin={12}
              interval="preserveStartEnd"
            />
            <YAxis
              axisLine={false}
              tickLine={false}
              tickFormatter={(value) => `₺${value / 1000}k`}
              width={56}
            />
            <Tooltip
              contentStyle={chartTooltipStyle}
              formatter={(value, name) => [
                `₺${Number(value).toLocaleString("en-US")}`,
                name,
              ]}
            />
            <Area
              dataKey="actual"
              name="Actual sales"
              fill="#edf3fe"
              stroke={chartColors.blue}
              strokeWidth={2}
              isAnimationActive={false}
              hide={!isVisible("actual")}
            />
            <Line
              dataKey="average"
              name="Moving average"
              stroke={chartColors.green}
              strokeWidth={1.8}
              dot={false}
              isAnimationActive={false}
              hide={!isVisible("average")}
            />
            <Line
              dataKey="previous"
              name="Previous period"
              stroke="#92a1b8"
              strokeWidth={1.3}
              strokeDasharray="3 4"
              dot={false}
              isAnimationActive={false}
              hide={!isVisible("previous")}
            />
            <ReferenceLine
              x={selectedLabel}
              stroke="#8395b3"
              strokeDasharray="3 3"
            />
          </ComposedChart>
        </ChartFrame>
      )}
    </ChartExplorer>
  );
}
export function ForecastSummaryChart({ data }: { data: ChartPoint[] }) {
  return (
    <ChartExplorer
      data={data}
      title="Store demand outlook"
      pointLabel="Date"
      exportName="store-demand-values.csv"
      series={[
        {
          key: "demand",
          label: "Historical demand",
          color: "#9dbef7",
          unit: "units",
        },
        {
          key: "forecast",
          label: "Forecast demand",
          color: chartColors.blue,
          unit: "units",
        },
      ]}
    >
      {({ selectedLabel, isVisible, onChartClick }) => (
        <ChartFrame
          height={160}
          label="Store demand historical and next seven days forecast"
        >
          <ComposedChart
            data={data}
            accessibilityLayer
            onClick={onChartClick}
            margin={{ top: 12, right: 3, bottom: 0, left: 3 }}
          >
            <ReferenceArea x1="Nov 1" x2="Nov 7" fill="#f2f6ff" />
            <XAxis
              dataKey="label"
              axisLine={false}
              tickLine={false}
              interval="preserveStartEnd"
              minTickGap={25}
            />
            <Tooltip
              contentStyle={chartTooltipStyle}
              formatter={(value, name) => [`${value} units`, name]}
            />
            <Bar
              dataKey="demand"
              name="Historical demand"
              fill="#d4e2fd"
              radius={[2, 2, 0, 0]}
              barSize={13}
              isAnimationActive={false}
              hide={!isVisible("demand")}
            />
            <Bar
              dataKey="forecast"
              name="Forecast"
              fill="#96b8fb"
              radius={[2, 2, 0, 0]}
              barSize={13}
              isAnimationActive={false}
              hide={!isVisible("forecast")}
            />
            <Line
              dataKey="forecast"
              name="Forecast trend"
              tooltipType="none"
              stroke={chartColors.blue}
              strokeDasharray="3 3"
              strokeWidth={1.8}
              dot={false}
              isAnimationActive={false}
              hide={!isVisible("forecast")}
            />
            <ReferenceLine
              x={selectedLabel}
              stroke="#8395b3"
              strokeDasharray="3 3"
            />
          </ComposedChart>
        </ChartFrame>
      )}
    </ChartExplorer>
  );
}
