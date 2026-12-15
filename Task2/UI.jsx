import React, { useState, useEffect, useMemo } from "react";
import {
  TrendingUp,
  Package,
  Users,
  Search,
  ChevronRight,
  ArrowUpRight,
  ArrowDownRight,
  DollarSign,
  ShoppingBag,
  Wallet,
  Percent,
  ArrowUpDown,
  BarChart3,
  ChevronLeft,
} from "lucide-react";
import { fmt, compact } from "../lib/data";

function Empty({ text = "No records match these filters." }) {
  return (
    <div className="empty">
      <div className="empty-icon">
        <BarChart3 size={26} />
      </div>
      <strong>No data to display</strong>
      <span>{text}</span>
    </div>
  );
}
function Section({ title, subtitle, children, action, className = "" }) {
  return (
    <section className={"panel " + className}>
      <div className="panel-head">
        <div>
          <h3>{title}</h3>
          {subtitle && <p>{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}
function MiniTag({ children, tone = "blue" }) {
  return <span className={"tag " + tone}>{children}</span>;
}
function Kpis({ data, precision = 0, subset }) {
  const details = [
    ["sales", "Total sales", DollarSign, "money"],
    ["profit", "Total profit", Wallet, "money"],
    ["orders", "Total orders", ShoppingBag, "number"],
    ["customers", "Total customers", Users, "number"],
    ["aov", "Avg. order value", TrendingUp, "money"],
    ["margin", "Profit margin", Percent, "percent"],
  ];
  return (
    <div
      className={
        "kpi-grid " +
        (subset ? "three " : "") +
        (precision === 2 ? "with-decimals" : "")
      }
      title={`Compared with previous equal-length period: ${data.period.previous_start} to ${data.period.previous_end}`}
    >
      {details
        .filter((r) => !subset || subset.includes(r[0]))
        .map(([key, label, Icon, type], i) => {
          let change = data.comparisons[key];
          return (
            <div className="kpi-card" key={key}>
              <div className="kpi-top">
                <span>{label}</span>
                <div className={"kpi-icon k" + i}>
                  <Icon size={16} />
                </div>
              </div>
              <div
                className={
                  "kpi-value " +
                  (key === "profit"
                    ? data.kpis[key] >= 0
                      ? "positive"
                      : "negative"
                    : "")
                }
                title={fmt(data.kpis[key], type, 2)}
              >
                {fmt(data.kpis[key], type, precision)}
              </div>
              <div className="kpi-bottom">
                {change === null ? (
                  <span className="baseline">— No prior-period data</span>
                ) : (
                  <>
                    <span className={change >= 0 ? "positive" : "negative"}>
                      {change >= 0 ? (
                        <ArrowUpRight size={13} />
                      ) : (
                        <ArrowDownRight size={13} />
                      )}{" "}
                      {Math.abs(change).toFixed(1)}%
                    </span>
                    <span>vs. previous period</span>
                  </>
                )}
              </div>
            </div>
          );
        })}
    </div>
  );
}
function DataTable({
  rows,
  columns,
  searchPlaceholder = "Search records…",
  defaultSort = "sales",
  pageSize = 10,
  compactMode = false,
}) {
  const [search, setSearch] = useState(""),
    [sort, setSort] = useState(defaultSort),
    [direction, setDirection] = useState(-1),
    [page, setPage] = useState(1);
  const filtered = useMemo(
    () =>
      rows
        .filter((r) =>
          Object.values(r).some((v) =>
            String(v).toLowerCase().includes(search.toLowerCase()),
          ),
        )
        .sort((a, b) =>
          typeof a[sort] === "number"
            ? (a[sort] - b[sort]) * direction
            : String(a[sort] ?? "").localeCompare(String(b[sort] ?? "")) *
              direction,
        ),
    [rows, search, sort, direction],
  );
  useEffect(() => setPage(1), [search, rows, sort, direction]);
  const pages = Math.max(1, Math.ceil(filtered.length / pageSize));
  return (
    <div className={compactMode ? "data-table compact-table" : "data-table"}>
      <div className="table-tools">
        <div className="input-icon">
          <Search size={15} />
          <input
            aria-label={searchPlaceholder}
            value={search}
            placeholder={searchPlaceholder}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <span>{fmt(filtered.length, "number")} records</span>
      </div>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c.key}>
                  <button
                    onClick={() => {
                      if (sort === c.key) setDirection(-direction);
                      else {
                        setSort(c.key);
                        setDirection(-1);
                      }
                    }}
                  >
                    {c.label}
                    <ArrowUpDown
                      size={12}
                      className={sort === c.key ? "sorted" : ""}
                    />
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered
              .slice((page - 1) * pageSize, page * pageSize)
              .map((r, i) => (
                <tr key={`${r.id || r.name || "row"}-${i}`}>
                  {columns.map((c) => (
                    <td key={c.key} className={c.numeric ? "numeric" : ""}>
                      {c.render ? c.render(r[c.key], r) : r[c.key]}
                    </td>
                  ))}
                </tr>
              ))}
          </tbody>
        </table>
        {!filtered.length && (
          <Empty text="Try another search or adjust your dashboard filters." />
        )}
      </div>
      <div className="table-footer">
        <span>
          Showing {filtered.length ? (page - 1) * pageSize + 1 : 0}–
          {Math.min(page * pageSize, filtered.length)} of{" "}
          {fmt(filtered.length, "number")}
        </span>
        <div>
          <button
            aria-label="Previous page"
            className="icon-button"
            onClick={() => setPage(page - 1)}
            disabled={page <= 1}
          >
            <ChevronLeft size={15} />
          </button>
          <span>
            Page {page} of {pages}
          </span>
          <button
            aria-label="Next page"
            className="icon-button"
            onClick={() => setPage(page + 1)}
            disabled={page >= pages}
          >
            <ChevronRight size={15} />
          </button>
        </div>
      </div>
    </div>
  );
}
const productColumns = [
  {
    key: "name",
    label: "Product name",
    render: (v, r) => (
      <div className="name-cell">
        <span className="table-product-icon">
          <Package size={15} />
        </span>
        <span title={v}>
          {v}
          <small>{r.id}</small>
        </span>
      </div>
    ),
  },
  {
    key: "category",
    label: "Category",
    render: (v) => (
      <MiniTag
        tone={
          v === "Technology" ? "blue" : v === "Furniture" ? "purple" : "teal"
        }
      >
        {v}
      </MiniTag>
    ),
  },
  {
    key: "sales",
    label: "Sales",
    numeric: true,
    render: (v) => fmt(v, "money", 2),
  },
  {
    key: "quantity",
    label: "Quantity",
    numeric: true,
    render: (v) => fmt(v, "number"),
  },
  {
    key: "profit",
    label: "Profit",
    numeric: true,
    render: (v) => (
      <span className={v >= 0 ? "positive" : "negative"}>
        {fmt(v, "money", 2)}
      </span>
    ),
  },
  {
    key: "margin",
    label: "Margin",
    numeric: true,
    render: (v) => (
      <span className={v >= 0 ? "positive" : "negative"}>
        {fmt(v, "percent")}
      </span>
    ),
  },
];
const customerColumns = [
  {
    key: "name",
    label: "Customer",
    render: (v, r) => (
      <div className="name-cell">
        <span className="customer-avatar">
          {v
            .split(" ")
            .map((s) => s[0])
            .slice(0, 2)
            .join("")}
        </span>
        <span>
          {v}
          <small>{r.id}</small>
        </span>
      </div>
    ),
  },
  { key: "segment", label: "Segment", render: (v) => <MiniTag>{v}</MiniTag> },
  { key: "orders", label: "Orders", numeric: true },
  {
    key: "sales",
    label: "Sales",
    numeric: true,
    render: (v) => fmt(v, "money", 2),
  },
  {
    key: "profit",
    label: "Profit",
    numeric: true,
    render: (v) => (
      <span className={v >= 0 ? "positive" : "negative"}>
        {fmt(v, "money", 2)}
      </span>
    ),
  },
  {
    key: "margin",
    label: "Margin",
    numeric: true,
    render: (v) => fmt(v, "percent"),
  },
];

export {
  Empty,
  Section,
  MiniTag,
  Kpis,
  DataTable,
  productColumns,
  customerColumns,
};
