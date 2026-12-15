import React from "react";
import {
  LayoutDashboard,
  TrendingUp,
  ChartPie,
  Package,
  Users,
  Database,
  FileText,
  Settings,
  Globe,
} from "lucide-react";

const NAV = [
  ["overview", "Executive Overview", LayoutDashboard],
  ["sales", "Sales Analytics", TrendingUp],
  ["profit", "Profit Analytics", ChartPie],
  ["regional", "Regional Performance", Globe],
  ["products", "Product Performance", Package],
  ["customers", "Customer Analytics", Users],
  ["data", "Data Management", Database],
  ["reports", "Reports & Export", FileText],
  ["settings", "Settings", Settings],
];
const COLORS = [
  "#3978ef",
  "#18b7a0",
  "#f0b25e",
  "#8b7bdb",
  "#5fb4df",
  "#ee8293",
];
const DEFAULT_FILTERS = {
  start: "",
  end: "",
  region: "",
  category: "",
  segment: "",
  state: "",
};
const fmt = (n, kind = "money", digits = 0) =>
  kind === "money"
    ? new Intl.NumberFormat("en-US", {
        style: "currency",
        currency: "USD",
        maximumFractionDigits: digits,
      }).format(n || 0)
    : kind === "percent"
      ? `${(n || 0).toFixed(1)}%`
      : new Intl.NumberFormat("en-US", {
          maximumFractionDigits: digits,
        }).format(n || 0);
const compact = (n) =>
  Math.abs(n) >= 1e6
    ? `${(n / 1e6).toFixed(2)}M`
    : Math.abs(n) >= 1000
      ? `${(n / 1000).toFixed(Math.abs(n) >= 100000 ? 0 : 1)}k`
      : `${Number(n || 0).toFixed(0)}`;
const axisMoney = (n) => `$${compact(n)}`;
const shortDate = (d) =>
  new Date(d + "T00:00:00").toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
const monthLabel = (v) =>
  /^\d{4}-\d{2}$/.test(v)
    ? new Date(v + "-01T00:00:00").toLocaleDateString("en-US", {
        month: "short",
        year: "2-digit",
      })
    : v;
function query(filters) {
  const p = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v) p.set(k, v);
  });
  return p.toString();
}
async function api(path, options = {}) {
  const r = await fetch("/api" + path, options);
  if (!r.ok) {
    let j;
    try {
      j = await r.json();
    } catch {}
    const d = j?.detail;
    throw new Error(
      typeof d === "object"
        ? `${d.message} ${d.missing_columns?.join(", ") || ""}`
        : d || "Request failed. Please try again.",
    );
  }
  return r.json();
}

export {
  NAV,
  COLORS,
  DEFAULT_FILTERS,
  fmt,
  compact,
  axisMoney,
  shortDate,
  monthLabel,
  query,
  api,
};
