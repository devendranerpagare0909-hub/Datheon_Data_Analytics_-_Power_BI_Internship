import React from "react";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Treemap,
  ReferenceLine,
} from "recharts";
import { COLORS, fmt, compact, axisMoney, monthLabel } from "../lib/data";
import { Empty } from "../components/UI";

function Tip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="chart-tip">
      <strong>{monthLabel(label || payload[0]?.name || "")}</strong>
      {payload.map((p, i) => (
        <div key={i}>
          <i style={{ background: p.color || p.fill || COLORS[i] }} />
          {String(p.name).replace(/^./, (s) => s.toUpperCase())}
          <b>
            {p.name === "orders" || p.name === "value"
              ? fmt(p.value, "number")
              : fmt(p.value, "money", 2)}
          </b>
        </div>
      ))}
    </div>
  );
}
function TrendChart({ rows, mode = "both", height = 260, animation = true }) {
  if (!rows?.length) return <Empty />;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart
        data={rows}
        margin={{ top: 18, right: 14, left: 0, bottom: 0 }}
      >
        <defs>
          <linearGradient id="salesFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#3978ef" stopOpacity={0.17} />
            <stop offset="100%" stopColor="#3978ef" stopOpacity={0.005} />
          </linearGradient>
          <linearGradient id="profitFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#18b7a0" stopOpacity={0.18} />
            <stop offset="100%" stopColor="#18b7a0" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid
          vertical={false}
          stroke="#edf0f5"
          strokeDasharray="3 4"
        />
        <XAxis
          dataKey="name"
          tickFormatter={monthLabel}
          tick={{ fill: "#8994a6", fontSize: 10 }}
          axisLine={false}
          tickLine={false}
          minTickGap={40}
          dy={9}
        />
        <YAxis
          tickFormatter={axisMoney}
          tick={{ fill: "#8994a6", fontSize: 10 }}
          axisLine={false}
          tickLine={false}
          width={55}
        />
        <Tooltip content={<Tip />} />
        {mode !== "profit" && (
          <Area
            name="sales"
            type="monotone"
            dataKey="sales"
            stroke="#3978ef"
            strokeWidth={2.5}
            fill="url(#salesFill)"
            activeDot={{ r: 5, strokeWidth: 3, stroke: "#fff" }}
            isAnimationActive={animation}
          />
        )}
        {mode !== "sales" && (
          <Area
            name="profit"
            type="monotone"
            dataKey="profit"
            stroke="#18b7a0"
            strokeWidth={2}
            fill="url(#profitFill)"
            isAnimationActive={animation}
          />
        )}
      </AreaChart>
    </ResponsiveContainer>
  );
}
function Bars({
  rows,
  metric = "sales",
  horizontal = false,
  height = 260,
  onClick,
  both = false,
}) {
  if (!rows?.length) return <Empty />;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart
        data={rows}
        layout={horizontal ? "vertical" : "horizontal"}
        margin={{ top: 10, left: horizontal ? 0 : 0, right: 20, bottom: 0 }}
        barGap={4}
      >
        <CartesianGrid
          stroke="#edf0f5"
          horizontal={!horizontal}
          vertical={horizontal}
          strokeDasharray="3 4"
        />
        {horizontal ? (
          <>
            <XAxis
              type="number"
              tickFormatter={axisMoney}
              tick={{ fontSize: 10, fill: "#8994a6" }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={110}
              tick={{ fontSize: 11, fill: "#64748b" }}
              tickFormatter={(v) => (v.length > 18 ? v.slice(0, 16) + "…" : v)}
              axisLine={false}
              tickLine={false}
            />
          </>
        ) : (
          <>
            <XAxis
              dataKey="name"
              tick={{ fontSize: 10, fill: "#8994a6" }}
              tickFormatter={(v) => (v.length > 17 ? v.slice(0, 15) + "…" : v)}
              axisLine={false}
              tickLine={false}
              dy={7}
            />
            <YAxis
              tickFormatter={axisMoney}
              tick={{ fontSize: 10, fill: "#8994a6" }}
              width={55}
              axisLine={false}
              tickLine={false}
            />
          </>
        )}
        <Tooltip content={<Tip />} cursor={{ fill: "#f1f5fb" }} />
        <ReferenceLine
          y={horizontal ? undefined : 0}
          x={horizontal ? 0 : undefined}
          stroke="#dce3ed"
        />
        <Bar
          dataKey={metric}
          name={metric}
          radius={horizontal ? [0, 4, 4, 0] : [4, 4, 0, 0]}
          maxBarSize={horizontal ? 20 : 35}
          onClick={(v) => onClick?.(v)}
          cursor={onClick ? "pointer" : "default"}
        >
          {rows.map((r, i) => (
            <Cell
              key={i}
              fill={
                r[metric] < 0
                  ? "#e66b7b"
                  : metric === "profit"
                    ? "#18b7a0"
                    : horizontal
                      ? COLORS[i % COLORS.length]
                      : "#3978ef"
              }
            />
          ))}
        </Bar>
        {both && (
          <Bar
            dataKey="profit"
            name="profit"
            fill="#18b7a0"
            radius={[4, 4, 0, 0]}
            maxBarSize={30}
          >
            {rows.map((r, i) => (
              <Cell key={i} fill={r.profit < 0 ? "#e66b7b" : "#18b7a0"} />
            ))}
          </Bar>
        )}
      </BarChart>
    </ResponsiveContainer>
  );
}
function Donut({
  rows,
  metric = "sales",
  onClick,
  centerLabel = "TOTAL SALES",
  pie = false,
}) {
  const total = rows.reduce((s, r) => s + r[metric], 0);
  return (
    <div className="donut-block">
      {rows.length ? (
        <>
          <div className="donut-wrap">
            <ResponsiveContainer width="100%" height={205}>
              <PieChart>
                <Pie
                  data={rows}
                  dataKey={metric}
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={pie ? 0 : 68}
                  outerRadius={88}
                  paddingAngle={pie ? 1 : 5}
                  cornerRadius={pie ? 2 : 5}
                  isAnimationActive={false}
                  stroke="none"
                  onClick={(r) => onClick?.(r.name)}
                  cursor={onClick ? "pointer" : "default"}
                >
                  {rows.map((r, i) => (
                    <Cell key={r.name} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v) => fmt(v, "money", 2)} />
              </PieChart>
            </ResponsiveContainer>
            {!pie && (
              <div className="donut-center">
                <span>{centerLabel}</span>
                <b>${compact(total)}</b>
              </div>
            )}
          </div>
          <div className="donut-legend">
            {rows.map((r, i) => (
              <button
                key={r.name}
                onClick={() => onClick?.(r.name)}
                disabled={!onClick}
              >
                <span>
                  <i style={{ background: COLORS[i % COLORS.length] }} />
                  {r.name}
                </span>
                <b>{total ? ((r[metric] / total) * 100).toFixed(1) : 0}%</b>
              </button>
            ))}
          </div>
        </>
      ) : (
        <Empty />
      )}
    </div>
  );
}
function TreeNode({ x, y, width, height, name, index, depth }) {
  if (!depth || width < 15 || height < 15) return null;
  return (
    <g>
      <rect
        x={x + 2}
        y={y + 2}
        width={Math.max(0, width - 4)}
        height={Math.max(0, height - 4)}
        rx={6}
        fill={COLORS[index % COLORS.length]}
        opacity={0.93}
      />
      {width > 65 && height > 28 && (
        <text x={x + 12} y={y + 23} fill="white" fontSize={11}>
          {name?.length > width / 7
            ? name.slice(0, Math.floor(width / 7) - 2) + "…"
            : name}
        </text>
      )}
    </g>
  );
}
function TreeChart({ rows, onClick }) {
  if (!rows.length) return <Empty />;
  return (
    <ResponsiveContainer width="100%" height={275}>
      <Treemap
        data={rows}
        dataKey="sales"
        nameKey="name"
        content={<TreeNode />}
        onClick={(v) => onClick?.(v?.name)}
      >
        <Tooltip formatter={(v) => fmt(v, "money", 2)} />
      </Treemap>
    </ResponsiveContainer>
  );
}

export { TrendChart, Bars, Donut, TreeChart };
