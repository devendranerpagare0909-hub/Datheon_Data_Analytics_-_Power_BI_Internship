import React, { useState, useEffect } from "react";
import { RefreshCw, Check } from "lucide-react";
import { compact } from "../lib/data";
import { Section } from "../components/UI";

function SettingsPage({ settings, setSettings, notify, resetFilters }) {
  const [draft, setDraft] = useState(settings);
  useEffect(() => setDraft(settings), [settings]);
  const change = (k, v) => setDraft((d) => ({ ...d, [k]: v }));
  function save() {
    setSettings(draft);
    localStorage.setItem("salesvision-settings", JSON.stringify(draft));
    notify("Your workspace preferences have been saved.");
  }
  return (
    <div className="settings-layout">
      <Section
        title="Workspace preferences"
        subtitle="Make SalesVision work the way you do"
      >
        <div className="settings-form">
          <label>
            Display name
            <input
              aria-label="Display name"
              value={draft.name}
              maxLength={60}
              onChange={(e) => change("name", e.target.value)}
            />
            <small>
              Shown in the workspace profile. This is a local demo workspace,
              not an authenticated account.
            </small>
          </label>
          <label>
            Financial precision
            <select
              value={draft.precision}
              onChange={(e) => change("precision", Number(e.target.value))}
            >
              <option value="0">Whole dollars ($1,235)</option>
              <option value="2">Two decimals ($1,234.56)</option>
            </select>
            <small>
              Applies to dashboard KPI cards. Exports retain financial
              precision.
            </small>
          </label>
          <div className="setting-toggle">
            <div>
              <b>Chart animations</b>
              <small>Animate time-series charts as your data changes.</small>
            </div>
            <button
              role="switch"
              aria-checked={draft.animations}
              aria-label="Chart animations"
              className={"toggle " + (draft.animations ? "on" : "")}
              onClick={() => change("animations", !draft.animations)}
            >
              <i />
            </button>
          </div>
          <div className="setting-toggle">
            <div>
              <b>Compact data tables</b>
              <small>
                Fit more product and customer information on screen.
              </small>
            </div>
            <button
              role="switch"
              aria-checked={draft.compact}
              aria-label="Compact tables"
              className={"toggle " + (draft.compact ? "on" : "")}
              onClick={() => change("compact", !draft.compact)}
            >
              <i />
            </button>
          </div>
          <div className="settings-actions">
            <button className="button primary" onClick={save}>
              <Check size={16} />
              Save preferences
            </button>
            <button
              className="button secondary"
              onClick={() => setDraft(settings)}
            >
              Discard changes
            </button>
          </div>
        </div>
      </Section>
      <div>
        <Section
          title="About this workspace"
          subtitle="SalesVision · Executive Intelligence"
        >
          <div className="about-list">
            <div>
              <span>Version</span>
              <b>1.0.0</b>
            </div>
            <div>
              <span>Data storage</span>
              <b>SQLite · Star schema</b>
            </div>
            <div>
              <span>Reporting currency</span>
              <b>USD ($) · Source currency</b>
            </div>
            <div>
              <span>Comparison</span>
              <b>Previous equal-length period</b>
            </div>
            <div>
              <span>Date presets</span>
              <b>Current calendar date</b>
            </div>
            <div>
              <span>Privacy</span>
              <b>Self-hosted workspace</b>
            </div>
          </div>
        </Section>
        <Section
          title="Reset analysis"
          subtitle="Return to a complete view of your active dataset"
        >
          <p className="settings-note">
            Clear all global filters and restore the full available date range.
            Your datasets and saved preferences will not be changed.
          </p>
          <button
            className="button secondary reset-button"
            onClick={() => {
              resetFilters();
              notify("Filters reset to the full dataset.");
            }}
          >
            <RefreshCw size={15} />
            Reset dashboard filters
          </button>
        </Section>
      </div>
    </div>
  );
}

export { SettingsPage };
