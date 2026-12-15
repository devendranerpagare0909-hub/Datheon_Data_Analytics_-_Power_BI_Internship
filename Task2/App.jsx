import React, { useState, useEffect, useRef, useCallback } from "react";
import {
  ChartNoAxesCombined,
  Package,
  Settings,
  Search,
  Bell,
  ChevronDown,
  ChevronRight,
  ArrowUpRight,
  ArrowRight,
  Download,
  CalendarDays,
  SlidersHorizontal,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  X,
  Menu,
  Info,
  LoaderCircle,
  CheckCheck,
  Layers,
} from "lucide-react";
import {
  NAV,
  DEFAULT_FILTERS,
  compact,
  shortDate,
  query,
  api,
} from "./lib/data";
import { Empty } from "./components/UI";
import {
  Overview,
  SalesPage,
  ProfitPage,
  RegionalPage,
  ProductsPage,
  CustomersPage,
} from "./pages/Analytics";
import { DataPage } from "./pages/DataManagement";
import { ReportsPage } from "./pages/Reports";
import { SettingsPage } from "./pages/Settings";

function App() {
  const [page, setPageState] = useState(() => {
      const p = location.hash.slice(1);
      return NAV.some((n) => n[0] === p) ? p : "overview";
    }),
    [filters, setFilters] = useState(DEFAULT_FILTERS),
    [options, setOptions] = useState({}),
    [datasets, setDatasets] = useState([]),
    [a, setA] = useState(null),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(""),
    [refreshKey, setRefreshKey] = useState(0),
    [preset, setPreset] = useState("all"),
    [customOpen, setCustomOpen] = useState(false),
    [dateDraft, setDateDraft] = useState({ start: "", end: "" }),
    [extraOpen, setExtraOpen] = useState(false),
    [toast, setToast] = useState(null),
    [downloadBusy, setDownloadBusy] = useState(""),
    [sidebar, setSidebar] = useState(false),
    [searchOpen, setSearchOpen] = useState(false),
    [search, setSearch] = useState(""),
    [notifications, setNotifications] = useState(false),
    [settings, setSettings] = useState(() => {
      try {
        return {
          ...{
            name: "Alex Morgan",
            precision: 0,
            animations: true,
            compact: false,
          },
          ...JSON.parse(localStorage.getItem("salesvision-settings") || "{}"),
        };
      } catch {
        return {
          name: "Alex Morgan",
          precision: 0,
          animations: true,
          compact: false,
        };
      }
    });
  const timer = useRef(),
    abort = useRef(),
    qs = query(filters);
  const pageInfo = NAV.find((n) => n[0] === page);
  const notify = useCallback((message, type = "success") => {
    setToast({ message, type });
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setToast(null), 5500);
  }, []);
  function setPage(p) {
    setPageState(p);
    location.hash = p;
    setSidebar(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  useEffect(() => {
    const f = () => {
      let p = location.hash.slice(1);
      if (NAV.some((n) => n[0] === p)) setPageState(p);
    };
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  async function reload() {
    const [o, d] = await Promise.all([api("/filters"), api("/datasets")]);
    setOptions(o);
    setDatasets(d);
    setFilters({ ...DEFAULT_FILTERS, start: o.date_min, end: o.date_max });
    setPreset("all");
    setRefreshKey((k) => k + 1);
  }
  useEffect(() => {
    reload().catch((e) => {
      setError(e.message);
      setLoading(false);
    });
  }, []);
  useEffect(() => {
    if (!filters.start) return;
    const controller = new AbortController();
    setLoading(true);
    setError("");
    api("/analytics?" + qs, { signal: controller.signal })
      .then(setA)
      .catch((e) => {
        if (e.name !== "AbortError") setError(e.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [qs, refreshKey]);
  useEffect(() => {
    const f = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setSearchOpen((v) => !v);
      }
      if (e.key === "Escape") {
        setSearchOpen(false);
        setCustomOpen(false);
        setExtraOpen(false);
        setNotifications(false);
      }
    };
    window.addEventListener("keydown", f);
    return () => window.removeEventListener("keydown", f);
  }, []);
  function apply(key, value) {
    setFilters((f) => ({ ...f, [key]: value }));
    if (value) notify(`Filtered by ${key}: ${value}`);
  }
  function resetFilters() {
    setFilters({
      ...DEFAULT_FILTERS,
      start: options.date_min,
      end: options.date_max,
    });
    setPreset("all");
  }
  function datePreset(value) {
    setPreset(value);
    if (value === "custom") {
      setDateDraft({ start: filters.start, end: filters.end });
      setCustomOpen(true);
      return;
    }
    const now = new Date(),
      end = new Date(now);
    let start = new Date(now);
    if (value === "month")
      start = new Date(now.getFullYear(), now.getMonth(), 1);
    if (value === "quarter")
      start = new Date(
        now.getFullYear(),
        Math.floor(now.getMonth() / 3) * 3,
        1,
      );
    if (value === "year") start = new Date(now.getFullYear(), 0, 1);
    const iso = (d) =>
      `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    setFilters((f) => ({
      ...f,
      start: value === "all" ? options.date_min : iso(start),
      end: value === "all" ? options.date_max : iso(end),
    }));
    setCustomOpen(false);
  }
  async function download(kind) {
    setDownloadBusy(kind);
    try {
      const path =
        kind === "pdf"
          ? "/reports/pdf"
          : kind === "excel"
            ? "/export/excel"
            : "/export/csv";
      const r = await fetch("/api" + path + "?" + qs);
      if (!r.ok) {
        const j = await r.json();
        throw new Error(j.detail || "Could not generate report.");
      }
      const blob = await r.blob(),
        url = URL.createObjectURL(blob),
        link = document.createElement("a");
      link.href = url;
      link.download =
        kind === "pdf"
          ? "SalesVision-executive-report.pdf"
          : kind === "excel"
            ? "SalesVision-analytics.xlsx"
            : "SalesVision-filtered.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
      notify(`${kind.toUpperCase()} report downloaded successfully.`);
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setDownloadBusy("");
    }
  }
  const descriptions = {
    overview: "Your business at a glance. Every metric, a clearer picture.",
    sales: "Understand what drives revenue, from trends to transactions.",
    profit: "Go beyond revenue. Discover what truly drives your bottom line.",
    regional: "Explore your markets. Find your next opportunity.",
    products: "Understand your portfolio. Focus on the products that matter.",
    customers: "Know your customers. Build more valuable relationships.",
    data: "From raw records to reliable insights. Your data starts here.",
    reports: "Take your insights further with decision-ready reports.",
    settings: "A workspace designed around the way you work.",
  };
  const activeDataset = datasets.find((d) => d.active);
  const activeCount = ["region", "category", "segment", "state"].filter(
    (k) => filters[k],
  ).length;
  const searchResults = NAV.filter((n) =>
    n[1].toLowerCase().includes(search.toLowerCase()),
  );
  const productResults =
    search.length > 1
      ? (a?.products || [])
          .filter((p) => p.name.toLowerCase().includes(search.toLowerCase()))
          .slice(0, 3)
      : [];
  return (
    <div className="app-shell">
      {sidebar && (
        <div className="sidebar-backdrop" onClick={() => setSidebar(false)} />
      )}
      <aside className={"sidebar " + (sidebar ? "open" : "")}>
        <a
          className="brand"
          href="#overview"
          onClick={() => setPage("overview")}
        >
          <span className="brand-symbol">
            <ChartNoAxesCombined size={25} strokeWidth={2.4} />
          </span>
          <div>
            SalesVision<span>EXECUTIVE INTELLIGENCE</span>
          </div>
        </a>
        <div className="workspace-badge">
          <span className="workspace-icon">
            <Layers size={17} />
          </span>
          <div>
            <b>Superstore workspace</b>
            <small>Analytics workspace</small>
          </div>
          <ChevronDown size={13} />
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav>
          {NAV.slice(0, 6).map(([id, label, Icon]) => (
            <button
              key={id}
              className={page === id ? "active" : ""}
              onClick={() => setPage(id)}
            >
              <Icon size={18} />
              <span>{label}</span>
              {page === id && <i />}
            </button>
          ))}
        </nav>
        <div className="nav-label manage-label">MANAGEMENT</div>
        <nav>
          {NAV.slice(6).map(([id, label, Icon]) => (
            <button
              key={id}
              className={page === id ? "active" : ""}
              onClick={() => setPage(id)}
            >
              <Icon size={18} />
              <span>{label}</span>
              {page === id && <i />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-help">
            <span>
              <span className="live-dot" /> CONNECTED & READY
            </span>
            <h4>From data to direction.</h4>
            <p>
              Your next great decision
              <br />
              starts with a better insight.
            </p>
            <button onClick={() => setPage("reports")}>
              Explore your reports <ArrowUpRight size={14} />
            </button>
          </div>
          <button className="profile" onClick={() => setPage("settings")}>
            <span className="avatar">
              {settings.name
                .split(" ")
                .map((s) => s[0])
                .slice(0, 2)
                .join("")}
            </span>
            <div>
              <b>{settings.name || "Analyst"}</b>
              <small>Workspace analyst</small>
            </div>
            <Settings size={16} />
          </button>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="mobile-menu icon-button"
              aria-label="Toggle navigation"
              onClick={() => setSidebar(!sidebar)}
            >
              <Menu size={20} />
            </button>
            <span className="breadcrumb-workspace">Workspace</span>
            <ChevronRight size={13} />
            <b>{pageInfo[1]}</b>
          </div>
          <div className="topbar-actions">
            <button
              className="global-search"
              onClick={() => {
                setSearch("");
                setSearchOpen(true);
              }}
            >
              <Search size={15} />
              <span>Search anything...</span>
              <kbd>⌘ K</kbd>
            </button>
            <span className="topbar-divider" />
            <span className="live-status">
              <span className="live-dot" /> Live data
            </span>
            <div className="notification-wrap">
              <button
                className={
                  "icon-button notification-button " +
                  (notifications ? "selected" : "")
                }
                aria-label="Data notifications"
                onClick={() => setNotifications(!notifications)}
              >
                <Bell size={19} />
                <i />
              </button>
              {notifications && (
                <div className="notification-popover">
                  <h4>
                    Workspace status <CheckCheck size={15} />
                  </h4>
                  <div>
                    <CheckCircle2 size={20} />
                    <p>
                      <b>Dataset connected</b>
                      <span>{activeDataset?.name || "Loading dataset…"}</span>
                      <small>
                        {activeDataset?.row_count.toLocaleString()} validated
                        records ready for analysis.
                      </small>
                    </p>
                  </div>
                  <div>
                    <Info size={20} />
                    <p>
                      <b>Data quality report</b>
                      <small>
                        {activeDataset?.report.excluded_rows.toLocaleString()}{" "}
                        non-transaction or duplicate rows excluded.
                      </small>
                      <button
                        className="text-link"
                        onClick={() => {
                          setPage("data");
                          setNotifications(false);
                        }}
                      >
                        Review data quality <ArrowRight size={12} />
                      </button>
                    </p>
                  </div>
                </div>
              )}
            </div>
            <button
              className="top-avatar"
              aria-label="Open workspace settings"
              onClick={() => setPage("settings")}
            >
              {settings.name
                .split(" ")
                .map((s) => s[0])
                .slice(0, 2)
                .join("")}
            </button>
          </div>
        </header>
        <main>
          <div className="page-heading">
            <div>
              <div className="eyebrow">
                <span />
                YOUR BUSINESS, IN FOCUS
              </div>
              <h1>{pageInfo[1]}</h1>
              <p>{descriptions[page]}</p>
            </div>
            <div className="page-actions">
              {page === "data" ? (
                <a className="button secondary" href="/api/sample" download>
                  <Download size={15} />
                  Sample dataset
                </a>
              ) : (
                <button
                  className="button secondary refresh"
                  disabled={loading}
                  onClick={() => {
                    setRefreshKey((k) => k + 1);
                    notify("Analytics refreshed from the active dataset.");
                  }}
                >
                  <RefreshCw size={15} className={loading ? "spin" : ""} />
                  <span>Refresh</span>
                </button>
              )}
              <button
                className="button primary"
                disabled={!!downloadBusy || !a || loading || !!error}
                onClick={() => download("pdf")}
              >
                {downloadBusy === "pdf" ? (
                  <LoaderCircle size={15} className="spin" />
                ) : (
                  <Download size={15} />
                )}
                Export report
              </button>
            </div>
          </div>
          {page !== "settings" && (
            <div className="filters-bar">
              <div className="date-filter-wrap">
                <div className="date-select">
                  <CalendarDays size={15} />
                  <select
                    aria-label="Date period"
                    value={preset}
                    onChange={(e) => datePreset(e.target.value)}
                  >
                    <option value="all">All time</option>
                    <option value="today">Today</option>
                    <option value="month">This month</option>
                    <option value="quarter">This quarter</option>
                    <option value="year">This year</option>
                    <option value="custom">Custom range</option>
                  </select>
                  <ChevronDown size={12} />
                </div>
                <button
                  className="date-display"
                  onClick={() => {
                    setPreset("custom");
                    setDateDraft({ start: filters.start, end: filters.end });
                    setCustomOpen(!customOpen);
                  }}
                >
                  {filters.start
                    ? shortDate(filters.start) + " – " + shortDate(filters.end)
                    : "Loading date range…"}
                </button>
                {customOpen && (
                  <div className="date-popover">
                    <div className="popover-head">
                      <h4>Custom date range</h4>
                      <button
                        className="icon-button"
                        aria-label="Close date picker"
                        onClick={() => setCustomOpen(false)}
                      >
                        <X size={15} />
                      </button>
                    </div>
                    <label>
                      Start date
                      <input
                        aria-label="Start date"
                        type="date"
                        value={dateDraft.start}
                        onChange={(e) =>
                          setDateDraft((d) => ({ ...d, start: e.target.value }))
                        }
                      />
                    </label>
                    <label>
                      End date
                      <input
                        aria-label="End date"
                        type="date"
                        value={dateDraft.end}
                        onChange={(e) =>
                          setDateDraft((d) => ({ ...d, end: e.target.value }))
                        }
                      />
                    </label>
                    {dateDraft.start > dateDraft.end && (
                      <span className="negative">
                        Start must be before end.
                      </span>
                    )}
                    <button
                      className="button primary"
                      disabled={
                        !dateDraft.start ||
                        !dateDraft.end ||
                        dateDraft.start > dateDraft.end
                      }
                      onClick={() => {
                        setFilters((f) => ({ ...f, ...dateDraft }));
                        setCustomOpen(false);
                        setPreset("custom");
                      }}
                    >
                      Apply date range
                    </button>
                  </div>
                )}
              </div>
              <span className="filter-divider" />
              {[
                ["region", "All regions", options.regions],
                ["category", "All categories", options.categories],
                ["segment", "All segments", options.segments],
              ].map(([key, label, values]) => (
                <div
                  className={
                    "filter-select " + (filters[key] ? "has-value" : "")
                  }
                  key={key}
                >
                  <select
                    aria-label={label}
                    value={filters[key]}
                    onChange={(e) => apply(key, e.target.value)}
                  >
                    <option value="">{label}</option>
                    {values?.map((v) => (
                      <option value={v} key={v}>
                        {v}
                      </option>
                    ))}
                  </select>
                  <ChevronDown size={12} />
                </div>
              ))}
              <div className="more-filters-wrap">
                <button
                  className={
                    "button filter-more " + (filters.state ? "has-value" : "")
                  }
                  onClick={() => setExtraOpen(!extraOpen)}
                >
                  <SlidersHorizontal size={14} />
                  <span>Filters</span>
                  {activeCount > 0 && <b>{activeCount}</b>}
                </button>
                {extraOpen && (
                  <div className="more-popover">
                    <div className="popover-head">
                      <h4>Additional filters</h4>
                      <button
                        className="icon-button"
                        aria-label="Close additional filters"
                        onClick={() => setExtraOpen(false)}
                      >
                        <X size={15} />
                      </button>
                    </div>
                    <label>
                      State
                      <select
                        aria-label="State filter"
                        value={filters.state}
                        onChange={(e) => apply("state", e.target.value)}
                      >
                        <option value="">All states</option>
                        {options.states?.map((s) => (
                          <option key={s}>{s}</option>
                        ))}
                      </select>
                    </label>
                    <button
                      className="text-link"
                      onClick={() => {
                        resetFilters();
                        setExtraOpen(false);
                      }}
                    >
                      Reset all filters <RefreshCw size={13} />
                    </button>
                  </div>
                )}
              </div>
              <button
                className="reset-filters icon-button"
                title="Reset all filters"
                aria-label="Reset all filters"
                onClick={resetFilters}
              >
                <RefreshCw size={14} />
              </button>
            </div>
          )}
          {activeCount > 0 && page !== "settings" && (
            <div className="active-filters">
              <span>Filtered by</span>
              {["region", "category", "segment", "state"]
                .filter((k) => filters[k])
                .map((k) => (
                  <button key={k} onClick={() => apply(k, "")}>
                    {filters[k]}
                    <X size={12} />
                  </button>
                ))}
              <button className="clear-filters" onClick={resetFilters}>
                Clear all
              </button>
            </div>
          )}
          {error && (
            <div className="error-banner">
              <AlertCircle size={18} />
              <span>{error}</span>
              <button
                className="text-link"
                onClick={() => setRefreshKey((k) => k + 1)}
              >
                Try again
              </button>
            </div>
          )}
          {loading && !a ? (
            <div className="initial-loading">
              <LoaderCircle size={30} className="spin" />
              <h3>Bringing your business into focus</h3>
              <p>Calculating insights from your sales records…</p>
              <div className="loading-skeletons">
                <i />
                <i />
                <i />
              </div>
            </div>
          ) : (
            <div
              className={"page-content " + (loading ? "updating" : "")}
              aria-busy={loading}
            >
              {loading && (
                <div className="updating-label">
                  <LoaderCircle size={13} className="spin" /> Updating analytics
                </div>
              )}
              {a &&
                a.rows === 0 &&
                !["data", "settings", "reports"].includes(page) && (
                  <div className="no-period-banner">
                    <Info size={19} />
                    <div>
                      <b>No transactions in this selection.</b>
                      <span>
                        Your dataset covers {options.date_min} through{" "}
                        {options.date_max}. Calendar presets use today’s date.
                      </span>
                    </div>
                    <button className="button secondary" onClick={resetFilters}>
                      Show all data
                    </button>
                  </div>
                )}
              {a && page === "overview" && (
                <Overview
                  a={a}
                  setPage={setPage}
                  apply={apply}
                  settings={settings}
                />
              )}
              {a && page === "sales" && (
                <SalesPage a={a} apply={apply} settings={settings} />
              )}
              {a && page === "profit" && (
                <ProfitPage a={a} settings={settings} />
              )}
              {a && page === "regional" && (
                <RegionalPage
                  a={a}
                  filters={filters}
                  options={options}
                  apply={apply}
                />
              )}
              {a && page === "products" && (
                <ProductsPage a={a} settings={settings} apply={apply} />
              )}
              {a && page === "customers" && (
                <CustomersPage a={a} settings={settings} apply={apply} />
              )}
              {page === "data" && (
                <DataPage
                  datasets={datasets}
                  reload={reload}
                  notify={notify}
                  filters={filters}
                  refreshKey={refreshKey}
                />
              )}
              {a && page === "reports" && (
                <ReportsPage
                  a={a}
                  filters={filters}
                  download={download}
                  busy={downloadBusy}
                />
              )}
              {page === "settings" && (
                <SettingsPage
                  settings={settings}
                  setSettings={setSettings}
                  notify={notify}
                  resetFilters={resetFilters}
                />
              )}
            </div>
          )}
          <footer className="main-footer">
            <span>
              <span className="footer-logo">
                <ChartNoAxesCombined size={12} />
              </span>
              SalesVision <i>·</i> Clarity in every number.
            </span>
            <span>
              <span className="live-dot" />{" "}
              {activeDataset?.name || "Connecting dataset…"} <i>·</i> USD
            </span>
          </footer>
        </main>
      </div>
      {toast && (
        <div className={"toast " + toast.type}>
          {toast.type === "error" ? (
            <AlertCircle size={20} />
          ) : (
            <CheckCircle2 size={20} />
          )}
          <span>{toast.message}</span>
          <button aria-label="Dismiss message" onClick={() => setToast(null)}>
            <X size={16} />
          </button>
        </div>
      )}
      {searchOpen && (
        <div className="modal-overlay" onClick={() => setSearchOpen(false)}>
          <div className="command-modal" onClick={(e) => e.stopPropagation()}>
            <div className="command-input">
              <Search size={21} />
              <input
                autoFocus
                placeholder="Find a page or product…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <button onClick={() => setSearchOpen(false)}>ESC</button>
            </div>
            <div className="command-results">
              <small>WORKSPACE PAGES</small>
              {searchResults.map(([id, label, Icon]) => (
                <button
                  key={id}
                  onClick={() => {
                    setPage(id);
                    setSearchOpen(false);
                  }}
                >
                  <Icon size={18} />
                  <span>{label}</span>
                  <ArrowUpRight size={15} />
                </button>
              ))}
              {productResults.length > 0 && (
                <small>PRODUCTS IN YOUR SELECTION</small>
              )}
              {productResults.map((p) => (
                <button
                  key={p.id + p.name}
                  onClick={() => {
                    apply("category", p.category);
                    setPage("products");
                    setSearchOpen(false);
                  }}
                >
                  <Package size={18} />
                  <span>{p.name}</span>
                  <ArrowUpRight size={15} />
                </button>
              ))}
              {searchResults.length === 0 && productResults.length === 0 && (
                <Empty text="No pages or products match your search." />
              )}
            </div>
            <div className="command-footer">
              <Info size={13} /> Search pages or find a product’s category.
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export { App };
