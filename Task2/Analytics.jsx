import React, { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import {
  TrendingUp,
  Package,
  Users,
  Search,
  ArrowUpRight,
  ArrowRight,
  RefreshCw,
  Globe,
  Activity,
  Target,
} from "lucide-react";
import { COLORS, fmt, compact } from "../lib/data";
import {
  Empty,
  Section,
  MiniTag,
  Kpis,
  DataTable,
  productColumns,
  customerColumns,
} from "../components/UI";
import { TrendChart, Bars, Donut, TreeChart } from "../components/Charts";

function Overview({ a, setPage, apply, settings }) {
  const [mode, setMode] = useState("both"),
    [period, setPeriod] = useState("monthly");
  const total = a.kpis.sales;
  const highestProduct = a.products[0];
  return (
    <>
      <Kpis data={a} precision={settings.precision} />
      <div className="overview-main">
        <Section
          title="Sales & profit overview"
          subtitle="A clear view of your business performance over time"
          action={
            <div className="segmented">
              {["monthly", "quarterly"].map((p) => (
                <button
                  className={period === p ? "active" : ""}
                  key={p}
                  onClick={() => setPeriod(p)}
                >
                  {p === "monthly" ? "Monthly" : "Quarterly"}
                </button>
              ))}
            </div>
          }
        >
          <div className="chart-toolbar">
            <div className="legend-buttons">
              <button
                className={mode !== "profit" ? "" : "muted"}
                onClick={() => setMode(mode === "sales" ? "both" : "sales")}
              >
                <i style={{ background: COLORS[0] }} />
                Total sales
              </button>
              <button
                className={mode !== "sales" ? "" : "muted"}
                onClick={() => setMode(mode === "profit" ? "both" : "profit")}
              >
                <i style={{ background: COLORS[1] }} />
                Total profit
              </button>
            </div>
            <span className="subtle">
              USD · {period === "monthly" ? "Monthly" : "Quarterly"}
            </span>
          </div>
          <TrendChart
            rows={a[period]}
            mode={mode}
            height={257}
            animation={settings.animations}
          />
          <div className="chart-foot">
            <span>
              <span className="live-dot" /> {fmt(a.rows, "number")} transactions
              analyzed
            </span>
            <button className="text-link" onClick={() => setPage("sales")}>
              Explore sales analytics <ArrowRight size={13} />
            </button>
          </div>
        </Section>
        <Section
          title="Sales by category"
          subtitle="Revenue contribution across categories"
          action={
            <button
              className="icon-button"
              aria-label="View category analytics"
              onClick={() => setPage("products")}
            >
              <ArrowUpRight size={17} />
            </button>
          }
        >
          <Donut
            rows={a.categories}
            onClick={(name) => apply("category", name)}
          />
        </Section>
      </div>
      <div className="overview-bottom">
        <Section
          title="Regional performance"
          subtitle="Where your business performs best"
          action={
            <button className="text-link" onClick={() => setPage("regional")}>
              View all <ArrowUpRight size={14} />
            </button>
          }
        >
          <div className="region-list">
            {a.regions.map((r, i) => (
              <button key={r.name} onClick={() => apply("region", r.name)}>
                <div className="region-label">
                  <span className={"region-symbol symbol-" + i}>
                    <Globe size={16} />
                  </span>
                  <b>{r.name}</b>
                  <strong>{fmt(r.sales)}</strong>
                </div>
                <div className="progress-track">
                  <i
                    style={{
                      width: `${total ? (r.sales / total) * 100 : 0}%`,
                      background: COLORS[i % 6],
                    }}
                  />
                </div>
                <div className="region-meta">
                  <span>
                    {total ? ((r.sales / total) * 100).toFixed(1) : 0}% of total
                    sales
                  </span>
                  <span className={r.profit >= 0 ? "positive" : "negative"}>
                    {r.margin.toFixed(1)}% margin
                  </span>
                </div>
              </button>
            ))}
            {!a.regions.length && <Empty />}
          </div>
        </Section>
        <Section
          title="Top-performing products"
          subtitle="Your top 5 products by revenue"
          action={
            <button className="text-link" onClick={() => setPage("products")}>
              View all <ArrowUpRight size={14} />
            </button>
          }
        >
          <div className="top-products">
            <div className="mini-table-head">
              <span>PRODUCT</span>
              <span>SALES</span>
            </div>
            {a.products.slice(0, 5).map((p, i) => (
              <button
                className="top-product"
                key={p.id + p.name}
                onClick={() => {
                  apply("category", p.category);
                  setPage("products");
                }}
              >
                <span className="rank">{String(i + 1).padStart(2, "0")}</span>
                <span className="top-product-name" title={p.name}>
                  <strong>{p.name}</strong>
                  <small>{p.category}</small>
                </span>
                <b>{fmt(p.sales)}</b>
              </button>
            ))}
            {!a.products.length && <Empty />}
          </div>
        </Section>
        <section className="insight-card">
          <div className="insight-top">
            <span>
              <Activity size={15} /> BUSINESS PULSE
            </span>
            <span className="insight-spark">✧</span>
          </div>
          <h3>
            Better data.
            <br />
            Smarter decisions.
          </h3>
          <p>Your executive briefing, powered by the numbers that matter.</p>
          <div className="insight-item">
            <span className="insight-icon">
              <Globe size={17} />
            </span>
            <div>
              <small>Leading region</small>
              <strong>
                {a.best_region || "No data"}
                {a.regions[0] && (
                  <span>
                    {total
                      ? ((a.regions[0].sales / total) * 100).toFixed(1)
                      : 0}
                    % of sales
                  </span>
                )}
              </strong>
            </div>
          </div>
          <div className="insight-item">
            <span className="insight-icon">
              <Target size={17} />
            </span>
            <div>
              <small>Most profitable category</small>
              <strong>{a.best_category || "No data"}</strong>
            </div>
          </div>
          <div className="insight-item yoy-insight">
            <span className="insight-icon">
              <TrendingUp size={17} />
            </span>
            <div>
              <small>Latest-year sales growth</small>
              <strong>
                {a.yoy_sales_growth === null
                  ? "No prior-year baseline"
                  : `${a.yoy_sales_growth >= 0 ? "+" : ""}${a.yoy_sales_growth.toFixed(1)}%`}
                <span>
                  {a.yoy_period.current_end.slice(0, 4)} vs.{" "}
                  {a.yoy_period.previous_end.slice(0, 4)}
                </span>
              </strong>
            </div>
          </div>
          <button onClick={() => setPage("reports")}>
            Create executive report <ArrowUpRight size={16} />
          </button>
        </section>
      </div>
    </>
  );
}
function SalesPage({ a, apply, settings }) {
  return (
    <>
      <Kpis
        data={a}
        subset={["sales", "orders", "aov"]}
        precision={settings.precision}
      />
      <div className="grid-two">
        <Section
          title="Monthly sales trend"
          subtitle="Revenue development throughout your selected period"
        >
          <TrendChart
            rows={a.monthly}
            mode="sales"
            animation={settings.animations}
          />
        </Section>
        <Section
          title="Quarterly sales performance"
          subtitle="Compare revenue quarter by quarter"
        >
          <Bars rows={a.quarterly} />
        </Section>
        <Section
          title="Sales by category"
          subtitle="Click a category to focus your analysis"
        >
          <Donut
            rows={a.categories}
            onClick={(name) => apply("category", name)}
          />
        </Section>
        <Section
          title="Sales by sub-category"
          subtitle="Revenue distribution across your product portfolio"
        >
          <TreeChart rows={a.subcategories} />
        </Section>
        <Section
          title="Customer segment contribution"
          subtitle="Click a segment to filter all analytics"
        >
          <Donut
            rows={a.segments}
            onClick={(name) => apply("segment", name)}
            pie
          />
        </Section>
        <Section
          title="Sales by ship mode"
          subtitle="Revenue contribution by fulfillment method"
        >
          <Bars rows={a.ship_modes} horizontal height={300} />
        </Section>
      </div>
    </>
  );
}
function ProfitPage({ a, settings }) {
  const [scope, setScope] = useState("all");
  const profitable = [...a.products]
    .sort((x, y) => y.profit - x.profit)
    .filter((p) => p.profit > 0)
    .slice(0, 5);
  const losses = [...a.products]
    .sort((x, y) => x.profit - y.profit)
    .filter((p) => p.profit < 0)
    .slice(0, 5);
  return (
    <>
      <Kpis
        data={a}
        subset={["profit", "sales", "margin"]}
        precision={settings.precision}
      />
      <div className="grid-two">
        <Section
          title="Monthly profit trend"
          subtitle="Track your bottom line over time"
        >
          <TrendChart
            rows={a.monthly}
            mode="profit"
            animation={settings.animations}
          />
        </Section>
        <Section
          title="Sales vs. profit"
          subtitle="Revenue and profitability by category"
        >
          <Bars rows={a.categories} both />
        </Section>
        <Section
          title="Profit by category"
          subtitle="Positive and negative contribution"
        >
          <Bars rows={a.categories} metric="profit" horizontal />
        </Section>
        <Section
          title="Profit by sub-category"
          subtitle="Identify profit drivers and areas of concern"
        >
          <Bars
            rows={[...a.subcategories].sort((a, b) => b.profit - a.profit)}
            metric="profit"
            horizontal
            height={390}
          />
        </Section>
        <Section
          title="Most profitable products"
          subtitle="Top five products by absolute profit"
        >
          <Bars rows={profitable} metric="profit" horizontal height={280} />
        </Section>
        <Section
          title="Loss-making products"
          subtitle="Products requiring a closer look"
          action={<MiniTag tone="red">Action needed</MiniTag>}
        >
          <Bars rows={losses} metric="profit" horizontal height={280} />
        </Section>
      </div>
      <Section
        title="Product profitability matrix"
        subtitle="Explore the financial performance of every product"
        action={
          <select
            aria-label="Profitability filter"
            value={scope}
            onChange={(e) => setScope(e.target.value)}
          >
            <option value="all">All products</option>
            <option value="positive">Profitable products</option>
            <option value="negative">Loss-making products</option>
          </select>
        }
      >
        <DataTable
          rows={a.products.filter(
            (p) =>
              scope === "all" ||
              (scope === "positive" ? p.profit >= 0 : p.profit < 0),
          )}
          columns={productColumns}
          searchPlaceholder="Search products or categories…"
          compactMode={settings.compact}
        />
      </Section>
    </>
  );
}
function RegionalPage({ a, apply, filters, options }) {
  return (
    <>
      <div className="region-tabs">
        <button
          className={!filters.region ? "active" : ""}
          onClick={() => apply("region", "")}
        >
          All regions
        </button>
        {options.regions?.map((r) => (
          <button
            key={r}
            className={filters.region === r ? "active" : ""}
            onClick={() => apply("region", r)}
          >
            <Globe size={14} />
            {r}
          </button>
        ))}
      </div>
      <div className="regional-kpis">
        {a.regions.map((r, i) => (
          <div className="region-summary" key={r.name}>
            <div>
              <span style={{ background: COLORS[i % 6] }} />
              <h3>{r.name}</h3>
              <ArrowUpRight size={17} />
            </div>
            <b>{fmt(r.sales)}</b>
            <p>
              <span className={r.profit >= 0 ? "positive" : "negative"}>
                {fmt(r.profit)} profit
              </span>
              <span>{r.margin.toFixed(1)}% margin</span>
            </p>
          </div>
        ))}
      </div>
      <div className="grid-two">
        <Section
          title="Sales by region"
          subtitle="Click a bar to focus on a region"
        >
          <Bars rows={a.regions} onClick={(r) => apply("region", r.name)} />
        </Section>
        <Section
          title="Profit by region"
          subtitle="Compare regional contribution to the bottom line"
        >
          <Bars rows={a.regions} metric="profit" />
        </Section>
        <Section
          title="Top 10 states by sales"
          subtitle="Highest-revenue states"
        >
          <Bars
            rows={a.states.slice(0, 10)}
            horizontal
            height={340}
            onClick={(r) => apply("state", r.name)}
          />
        </Section>
        <Section
          title="Top 10 states by profit"
          subtitle="Most profitable state markets"
        >
          <Bars
            rows={[...a.states]
              .sort((x, y) => y.profit - x.profit)
              .slice(0, 10)}
            metric="profit"
            horizontal
            height={340}
            onClick={(r) => apply("state", r.name)}
          />
        </Section>
        <Section
          title="Regional sales treemap"
          subtitle="Click a region to explore"
        >
          <TreeChart
            rows={a.regions}
            onClick={(r) => r && apply("region", r)}
          />
        </Section>
        <Section
          title="Region comparison"
          subtitle="Sales and profit side by side"
        >
          <Bars rows={a.regions} both height={280} />
        </Section>
      </div>
      <Section
        title="State-wise performance"
        subtitle="Sortable financial summary for each state"
      >
        <DataTable
          rows={a.states}
          searchPlaceholder="Search states…"
          columns={[
            { key: "name", label: "State" },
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
            { key: "orders", label: "Orders", numeric: true },
            {
              key: "margin",
              label: "Margin",
              numeric: true,
              render: (v) => fmt(v, "percent"),
            },
          ]}
        />
      </Section>
    </>
  );
}
function ProductsPage({ a, settings, apply }) {
  const [ranking, setRanking] = useState("sales");
  const top = [...a.products]
    .sort((x, y) => y[ranking] - x[ranking])
    .slice(0, 10);
  const bottom = [...a.products]
    .sort((x, y) => x[ranking] - y[ranking])
    .slice(0, 10);
  return (
    <>
      <div className="info-strip">
        <div>
          <Package size={20} />
          <span>
            <b>{a.products.length.toLocaleString()} products</b> in your
            selected portfolio
          </span>
        </div>
        <label>
          Rank products by{" "}
          <select value={ranking} onChange={(e) => setRanking(e.target.value)}>
            <option value="sales">Total sales</option>
            <option value="profit">Total profit</option>
          </select>
        </label>
      </div>
      <div className="grid-two">
        <Section
          title={`Top 10 products by ${ranking}`}
          subtitle="Your highest-performing products"
        >
          <Bars rows={top} metric={ranking} horizontal height={380} />
        </Section>
        <Section
          title={`Bottom 10 products by ${ranking}`}
          subtitle="Identify underperformers and opportunities"
        >
          <Bars rows={bottom} metric={ranking} horizontal height={380} />
        </Section>
        <Section
          title="Category contribution"
          subtitle="Click to explore a category"
        >
          <Donut
            rows={a.categories}
            onClick={(name) => apply("category", name)}
          />
        </Section>
        <Section
          title="Sub-category performance"
          subtitle="Sales and profit across the product mix"
        >
          <Bars rows={a.subcategories} both horizontal height={440} />
        </Section>
      </div>
      <Section
        title="Product performance explorer"
        subtitle="Search, sort and explore the complete product portfolio"
      >
        <DataTable
          rows={a.products}
          columns={productColumns}
          searchPlaceholder="Search products or categories…"
          compactMode={settings.compact}
        />
      </Section>
    </>
  );
}
function CustomersPage({ a, apply, settings }) {
  const repeat = a.kpis.customers
    ? (a.repeat_customers / a.kpis.customers) * 100
    : 0;
  return (
    <>
      <div className="simple-kpis">
        <div>
          <span>
            <Users size={18} /> Unique customers
          </span>
          <b>{fmt(a.kpis.customers, "number")}</b>
          <small>Across the selected period</small>
        </div>
        <div>
          <span>
            <RefreshCw size={18} /> Repeat customers
          </span>
          <b>{fmt(a.repeat_customers, "number")}</b>
          <small>Customers with more than one order</small>
        </div>
        <div>
          <span>
            <Target size={18} /> Repeat purchase rate
          </span>
          <b>{repeat.toFixed(1)}%</b>
          <small>Based on distinct order IDs</small>
        </div>
      </div>
      <div className="grid-two">
        <Section
          title="Top 10 customers by sales"
          subtitle="Your most valuable customer relationships"
        >
          <Bars rows={a.customers.slice(0, 10)} horizontal height={360} />
        </Section>
        <Section
          title="Top 10 customers by profit"
          subtitle="Customer contribution to profitability"
        >
          <Bars
            rows={[...a.customers]
              .sort((x, y) => y.profit - x.profit)
              .slice(0, 10)}
            metric="profit"
            horizontal
            height={360}
          />
        </Section>
        <Section
          title="Customer segment analysis"
          subtitle="Click a segment to focus your analysis"
        >
          <Donut rows={a.segments} onClick={(name) => apply("segment", name)} />
        </Section>
        <Section
          title="Customer sales distribution"
          subtitle="Number of customers by total spend"
        >
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={a.customer_distribution}
              margin={{ top: 30, left: 0, right: 15 }}
            >
              <CartesianGrid vertical={false} stroke="#edf0f5" />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tick={{ fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip />
              <Bar
                dataKey="value"
                name="Customers"
                fill="#3978ef"
                radius={[5, 5, 0, 0]}
                maxBarSize={45}
              />
            </BarChart>
          </ResponsiveContainer>
        </Section>
        <Section
          title="Repeat customer analysis"
          subtitle="Customer mix by purchase frequency"
        >
          <div className="repeat-content">
            <div className="repeat-number">
              {repeat.toFixed(1)}
              <span>%</span>
            </div>
            <h3>come back for more</h3>
            <p>
              {fmt(a.repeat_customers, "number")} repeat customers and{" "}
              {fmt(a.one_time_customers, "number")} single-order customers in
              this selection.
            </p>
            <div className="repeat-bar">
              <i style={{ width: `${repeat}%` }} />
            </div>
            <div className="legend-buttons">
              <span>
                <i style={{ background: COLORS[1] }} />
                Repeat
              </span>
              <span>
                <i style={{ background: "#e7edf5" }} />
                One-time
              </span>
            </div>
          </div>
        </Section>
        <Section
          title="Segment profitability"
          subtitle="Revenue and profit by customer segment"
        >
          <Bars rows={a.segments} both height={310} />
        </Section>
      </div>
      <Section
        title="Customer explorer"
        subtitle="Search customers and compare their lifetime value within this period"
      >
        <DataTable
          rows={a.customers}
          columns={customerColumns}
          searchPlaceholder="Search customer name, ID or segment…"
          compactMode={settings.compact}
        />
      </Section>
    </>
  );
}

export {
  Overview,
  SalesPage,
  ProfitPage,
  RegionalPage,
  ProductsPage,
  CustomersPage,
};
