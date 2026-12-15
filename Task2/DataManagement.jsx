import React, { useState, useEffect, useRef } from "react";
import {
  ArrowRight,
  Download,
  Check,
  CheckCircle2,
  AlertCircle,
  Upload,
  FileSpreadsheet,
  FileDown,
  CloudUpload,
  Info,
  LoaderCircle,
  ShieldCheck,
  Layers,
  HardDrive,
} from "lucide-react";
import { fmt, shortDate, query, api } from "../lib/data";
import { Empty, Section, MiniTag } from "../components/UI";

function DataPage({ datasets, reload, notify, filters, refreshKey }) {
  const [uploading, setUploading] = useState(false),
    [file, setFile] = useState(null),
    [validation, setValidation] = useState(null),
    [checking, setChecking] = useState(false),
    [drag, setDrag] = useState(false),
    [preview, setPreview] = useState(null),
    [previewPage, setPreviewPage] = useState(1),
    [error, setError] = useState("");
  const input = useRef();
  const active = datasets.find((d) => d.active);
  useEffect(() => {
    let cancel = false;
    api(
      "/datasets/preview?" + query({ ...filters, page: previewPage, limit: 8 }),
    )
      .then((d) => !cancel && setPreview(d))
      .catch((e) => !cancel && setError(e.message));
    return () => {
      cancel = true;
    };
  }, [filters, refreshKey, previewPage]);
  async function choose(f) {
    if (!f) return;
    setError("");
    setValidation(null);
    setFile(f);
    if (!/\.(csv|xlsx)$/i.test(f.name)) {
      setError("Only CSV and XLSX files are supported.");
      return;
    }
    if (f.size > 25 * 1024 * 1024) {
      setError("Maximum file size is 25 MB.");
      return;
    }
    setChecking(true);
    try {
      const form = new FormData();
      form.append("file", f);
      setValidation(
        await api("/datasets/validate", { method: "POST", body: form }),
      );
    } catch (e) {
      setError(e.message);
    } finally {
      setChecking(false);
    }
  }
  async function upload() {
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const r = await api("/datasets/upload", { method: "POST", body: form });
      setFile(null);
      setValidation(null);
      setPreviewPage(1);
      await reload();
      notify(
        `Dataset activated. ${r.report.accepted_rows.toLocaleString()} sales records imported.`,
      );
    } catch (e) {
      setError(e.message);
    } finally {
      setUploading(false);
    }
  }
  async function activate(id) {
    try {
      await api(`/datasets/${id}/activate`, { method: "POST" });
      setPreviewPage(1);
      await reload();
      notify("Active dataset updated. All analytics have been refreshed.");
    } catch (e) {
      notify(e.message, "error");
    }
  }
  return (
    <>
      <div className="data-top">
        <Section
          title="Bring your data into focus"
          subtitle="Upload your Superstore dataset to start exploring"
        >
          <div
            className={"upload-zone " + (drag ? "dragging" : "")}
            onDragOver={(e) => {
              e.preventDefault();
              setDrag(true);
            }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDrag(false);
              choose(e.dataTransfer.files[0]);
            }}
          >
            <div className="upload-icon">
              <CloudUpload size={29} />
            </div>
            <h3>{file ? file.name : "Drag & drop your dataset here"}</h3>
            <p>CSV or Excel (.xlsx) · Up to 25 MB · 21 required columns</p>
            <button
              className="button primary"
              onClick={() => input.current.click()}
              disabled={uploading}
            >
              <Upload size={15} />
              {file ? "Choose another file" : "Browse files"}
            </button>
            <input
              ref={input}
              type="file"
              accept=".csv,.xlsx"
              onChange={(e) => {
                choose(e.target.files[0]);
                e.target.value = "";
              }}
              hidden
            />
          </div>
          {checking && (
            <div className="upload-status">
              <LoaderCircle size={16} className="spin" /> Validating columns,
              dates and financial values…
            </div>
          )}
          {error && (
            <div className="error-banner">
              <AlertCircle size={17} />
              {error}
            </div>
          )}
          {validation && (
            <div className="validation-result">
              <div>
                <CheckCircle2 size={19} />
                <b>Validation complete</b>
              </div>
              <p>
                {validation.accepted_rows.toLocaleString()} valid records ·{" "}
                {validation.duplicate_rows.toLocaleString()} exact duplicates ·{" "}
                {validation.invalid_rows.toLocaleString()} invalid rows removed
              </p>
              <button
                className="button primary"
                onClick={upload}
                disabled={uploading}
              >
                {uploading ? (
                  <LoaderCircle size={15} className="spin" />
                ) : (
                  <Check size={15} />
                )}
                Import & activate dataset
              </button>
            </div>
          )}
        </Section>
        <Section
          title="A reliable foundation"
          subtitle="Clean data. Confident decisions."
        >
          <div className="quality-explainer">
            <div>
              <span>
                <ShieldCheck size={21} />
              </span>
              <div>
                <h4>Validated on arrival</h4>
                <p>
                  Required columns, dates, quantities and financial values are
                  checked before import.
                </p>
              </div>
            </div>
            <div>
              <span>
                <Layers size={21} />
              </span>
              <div>
                <h4>Duplicates handled</h4>
                <p>
                  Exact duplicate records are removed. Missing optional
                  dimensions are safely filled.
                </p>
              </div>
            </div>
            <div>
              <span>
                <HardDrive size={21} />
              </span>
              <div>
                <h4>Stored, not forgotten</h4>
                <p>
                  Your original upload and processed star-schema records persist
                  in SQLite.
                </p>
              </div>
            </div>
          </div>
          <a className="sample-link" href="/api/sample" download>
            <FileDown size={18} />
            <span>
              <b>Download sample Superstore data</b>
              <small>The original dataset supplied with this project</small>
            </span>
            <Download size={16} />
          </a>
        </Section>
      </div>
      {active && (
        <Section
          title="Active dataset quality summary"
          subtitle={active.name}
          action={
            <MiniTag tone="teal">
              <CheckCircle2 size={12} /> Ready for analysis
            </MiniTag>
          }
        >
          <div className="quality-stats">
            {[
              ["Source rows", active.report.source_rows],
              ["Accepted records", active.report.accepted_rows],
              ["Duplicates removed", active.report.duplicate_rows],
              ["Invalid rows removed", active.report.invalid_rows],
              ["Missing cells filled", active.report.filled_cells],
              ["Columns", active.column_count],
            ].map(([k, v]) => (
              <div key={k}>
                <span>{k}</span>
                <b>{fmt(v, "number")}</b>
              </div>
            ))}
          </div>
          <div className="quality-note">
            <Info size={16} />
            <p>
              {active.report.policy} Exclusion counts are sequential and do not
              overlap. Date coverage: {shortDate(active.report.date_min)} –{" "}
              {shortDate(active.report.date_max)}.
            </p>
          </div>
        </Section>
      )}
      <Section
        title="Dataset library"
        subtitle="Choose the data powering your entire dashboard"
      >
        <div className="dataset-library">
          {datasets.map((d) => (
            <div
              className={"dataset-row " + (d.active ? "selected" : "")}
              key={d.id}
            >
              <div className="dataset-file">
                <FileSpreadsheet size={23} />
              </div>
              <div className="dataset-name">
                <b>{d.name}</b>
                <span>
                  {fmt(d.row_count, "number")} records · {d.column_count}{" "}
                  columns · Imported{" "}
                  {new Date(d.created_at).toLocaleDateString()}
                </span>
              </div>
              {d.active ? (
                <MiniTag tone="teal">
                  <Check size={12} /> Active dataset
                </MiniTag>
              ) : (
                <button
                  className="button secondary"
                  onClick={() => activate(d.id)}
                >
                  Set as active <ArrowRight size={14} />
                </button>
              )}
            </div>
          ))}
        </div>
      </Section>
      <Section
        title="Record preview"
        subtitle="Processed transactions · Respects your current global filters"
        action={
          <span className="subtle">
            {preview?.total?.toLocaleString() || 0} records
          </span>
        }
      >
        <div className="table-scroll record-preview">
          <table>
            <thead>
              <tr>
                {preview?.columns.map((c) => (
                  <th key={c}>{c}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {preview?.rows.map((r, i) => (
                <tr key={i}>
                  {preview.columns.map((c) => (
                    <td key={c}>
                      {c === "Order Date" ? String(r[c]).slice(0, 10) : r[c]}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!preview?.rows.length && <Empty />}
        <div className="table-footer">
          <span>
            Page {previewPage} of {preview?.pages || 1}
          </span>
          <div>
            <button
              className="button secondary"
              disabled={previewPage <= 1}
              onClick={() => setPreviewPage(previewPage - 1)}
            >
              Previous
            </button>
            <button
              className="button secondary"
              disabled={previewPage >= (preview?.pages || 1)}
              onClick={() => setPreviewPage(previewPage + 1)}
            >
              Next
            </button>
          </div>
        </div>
      </Section>
      <Section
        title="Expected dataset schema"
        subtitle="Column names must match these headers exactly (surrounding whitespace is ignored)."
      >
        <div className="schema-chips">
          {[
            "Row ID",
            "Order ID",
            "Order Date",
            "Ship Date",
            "Ship Mode",
            "Customer ID",
            "Customer Name",
            "Segment",
            "Country",
            "City",
            "State",
            "Postal Code",
            "Region",
            "Product ID",
            "Category",
            "Sub-Category",
            "Product Name",
            "Sales",
            "Quantity",
            "Discount",
            "Profit",
          ].map((c) => (
            <code key={c}>{c}</code>
          ))}
        </div>
      </Section>
    </>
  );
}

export { DataPage };
