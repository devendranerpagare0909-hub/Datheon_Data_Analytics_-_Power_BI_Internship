import React from "react";
import {
  ChartNoAxesCombined,
  Database,
  FileText,
  Download,
  Check,
  FileSpreadsheet,
  LoaderCircle,
  ShieldCheck,
} from "lucide-react";
import { fmt, shortDate } from "../lib/data";
import { Section, MiniTag } from "../components/UI";

function ReportsPage({ a, filters, download, busy }) {
  return (
    <>
      <div className="report-hero">
        <div className="report-art">
          <FileText size={40} />
          <span>
            <Check size={18} />
          </span>
        </div>
        <div>
          <MiniTag tone="teal">DECISION-READY INTELLIGENCE</MiniTag>
          <h2>Your insights. Ready to share.</h2>
          <p>
            Turn your current analysis into a clear, professional report.
            <br />
            Every export reflects your active dataset and selected filters.
          </p>
        </div>
        <span className="report-hero-decoration">
          <ChartNoAxesCombined size={135} />
        </span>
      </div>
      <div className="export-grid">
        {[
          [
            "pdf",
            "Executive PDF report",
            "A polished, multi-page briefing with KPI comparisons, vector charts, regional results and top product profitability.",
            FileText,
            "Generate PDF",
            "PDF document",
          ],
          [
            "excel",
            "Analytics workbook",
            "A formatted Excel workbook with filtered records, executive KPIs, monthly trends, regions, products and customers.",
            FileSpreadsheet,
            "Export Excel",
            "XLSX workbook",
          ],
          [
            "csv",
            "Filtered transaction data",
            "Your complete filtered transaction-level dataset, ready for analysis in your preferred tool.",
            Database,
            "Export CSV",
            "CSV dataset",
          ],
        ].map(([kind, title, desc, Icon, label, type]) => (
          <section className={"panel export-card " + kind} key={kind}>
            <span className="export-icon">
              <Icon size={26} />
            </span>
            <MiniTag
              tone={kind === "pdf" ? "red" : kind === "excel" ? "teal" : "blue"}
            >
              {type}
            </MiniTag>
            <h3>{title}</h3>
            <p>{desc}</p>
            <ul>
              {(kind === "pdf"
                ? [
                    "6 executive KPI scorecards",
                    "Sales & profit vector charts",
                    "Regional and product analysis",
                  ]
                : kind === "excel"
                  ? [
                      "8 organized, filterable worksheets",
                      "Full product & customer tables",
                      "Report context and generation time",
                    ]
                  : [
                      "All 21 Superstore columns",
                      "Spreadsheet-formula protection",
                      "UTF-8 compatible format",
                    ]
              ).map((x) => (
                <li key={x}>
                  <Check size={14} />
                  {x}
                </li>
              ))}
            </ul>
            <button
              className="button primary"
              onClick={() => download(kind)}
              disabled={!!busy}
            >
              {busy === kind ? (
                <LoaderCircle className="spin" size={16} />
              ) : (
                <Download size={16} />
              )}{" "}
              {busy === kind ? "Preparing download…" : label}
            </button>
          </section>
        ))}
      </div>
      <Section
        title="Current report scope"
        subtitle="A preview of the data included in your next export"
        action={
          <MiniTag tone="teal">
            <span className="live-dot" /> Live selection
          </MiniTag>
        }
      >
        <div className="report-scope">
          <div>
            <span>Reporting period</span>
            <b>
              {shortDate(a.period.start)} – {shortDate(a.period.end)}
            </b>
          </div>
          {["region", "category", "segment", "state"].map((k) => (
            <div key={k}>
              <span>{k.charAt(0).toUpperCase() + k.slice(1)}</span>
              <b>
                {filters[k] ||
                  "All " + (k === "category" ? "categories" : k + "s")}
              </b>
            </div>
          ))}
          <div>
            <span>Transactions</span>
            <b>{fmt(a.rows, "number")}</b>
          </div>
        </div>
        <div className="report-kpis">
          <div>
            <small>Total sales</small>
            <b>{fmt(a.kpis.sales, "money", 2)}</b>
          </div>
          <div>
            <small>Total profit</small>
            <b>{fmt(a.kpis.profit, "money", 2)}</b>
          </div>
          <div>
            <small>Profit margin</small>
            <b>{fmt(a.kpis.margin, "percent")}</b>
          </div>
          <div>
            <small>Total orders</small>
            <b>{fmt(a.kpis.orders, "number")}</b>
          </div>
        </div>
      </Section>
      <div className="note-line">
        <ShieldCheck size={16} />
        <p>
          Reports are generated by the backend from actual records. PDF charts
          are vector-based for crisp printing at any resolution.
        </p>
      </div>
    </>
  );
}

export { ReportsPage };
