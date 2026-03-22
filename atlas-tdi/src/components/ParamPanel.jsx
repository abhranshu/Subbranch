import { useState } from "react";
import { PARAM_FIELDS, DEFAULT_PARAMS, DEVICE_ICON_MAP } from "../constants";

export default function ParamPanel({ deviceList, manualParams, setManualParams, onRunWithParams, loading }) {
  const [open, setOpen] = useState(true);
  const [activeTab, setActiveTab] = useState(deviceList[0] || "");

  const deviceParams = manualParams[activeTab] || { ...DEFAULT_PARAMS };

  const updateParam = (key, val) => {
    const num = parseFloat(val) || 0;
    setManualParams((prev) => ({
      ...prev,
      [activeTab]: { ...(prev[activeTab] || DEFAULT_PARAMS), [key]: num },
    }));
  };

  const resetDevice = () => {
    setManualParams((prev) => ({ ...prev, [activeTab]: { ...DEFAULT_PARAMS } }));
  };

  const resetAll = () => {
    setManualParams({});
  };

  const anyNonZero = Object.values(deviceParams).some((v) => v > 0);

  return (
    <div className="param-panel">
      <div className="param-header" onClick={() => setOpen((o) => !o)}>
        <div className="param-header-left">
          <span style={{ fontSize: 20 }}>🎛️</span>
          <div>
            <h3>Manual Parameter Input</h3>
            <p>Set exact feature values — ML model scores YOUR inputs</p>
          </div>
        </div>
        <span className={`param-toggle${open ? " open" : ""}`}>▼</span>
      </div>

      {open && (
        <div className="param-body">
          <div className="param-device-tabs">
            {deviceList.map((d) => {
              const p = manualParams[d] || {};
              const hasValues = Object.values(p).some((v) => v > 0);
              return (
                <button
                  key={d}
                  className={`param-dev-tab${activeTab === d ? " active" : ""}`}
                  onClick={() => setActiveTab(d)}
                >
                  {d.split(" ").slice(-1)[0]}
                  {hasValues && <span style={{ color: "#FF9933", marginLeft: 4 }}>●</span>}
                </button>
              );
            })}
          </div>

          <div
            style={{
              fontSize: 13, fontWeight: 700, color: "var(--navy)",
              marginBottom: 16, display: "flex", alignItems: "center", gap: 8,
            }}
          >
            <span style={{ fontSize: 16 }}>{DEVICE_ICON_MAP[activeTab] || "📟"}</span>
            {activeTab}
          </div>

          <div className="param-grid">
            {PARAM_FIELDS.map((field) => {
              const val = deviceParams[field.key] || 0;
              const isDanger = val >= field.danger;
              const isWarn = val >= field.normal_max && val < field.danger;
              const pct = Math.min(100, (val / field.max) * 100);
              const barColor = isDanger ? "#C62828" : isWarn ? "#FF9933" : "#138808";

              return (
                <div className="param-field" key={field.key}>
                  <div className="param-label">
                    {field.label}
                    <span>{field.unit}</span>
                  </div>
                  <div className="param-desc">{field.desc}</div>

                  <div className="param-slider-row">
                    <input
                      type="range"
                      className={`param-slider${isDanger ? " danger" : ""}`}
                      min={field.min} max={field.max} step={field.step}
                      value={val}
                      onChange={(e) => updateParam(field.key, e.target.value)}
                    />
                    <input
                      type="number"
                      className={`param-number${isDanger ? " danger" : ""}`}
                      min={field.min} max={field.max} step={field.step}
                      value={val}
                      onChange={(e) => updateParam(field.key, e.target.value)}
                    />
                  </div>

                  <div className="param-bar-bg">
                    <div className="param-bar-fill" style={{ width: `${pct}%`, background: barColor }} />
                  </div>

                  {val === 0 ? (
                    <div style={{ fontSize: 10, color: "var(--text-light)" }}>
                      ○ Not set — will use CICIoT2023 baseline
                    </div>
                  ) : isDanger ? (
                    <div className="param-danger-zone">
                      🔴 DANGER — far above normal ({field.normal_max} {field.unit})
                    </div>
                  ) : isWarn ? (
                    <div style={{ fontSize: 10, color: "#E65100", fontWeight: 600 }}>
                      🟠 WARNING — above normal range
                    </div>
                  ) : (
                    <div className="param-normal-zone">
                      🟢 NORMAL range (0–{field.normal_max} {field.unit})
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          <div className="param-actions">
            <div className={`param-status${anyNonZero ? " active" : ""}`}>
              {anyNonZero
                ? `⚡ ${Object.values(deviceParams).filter((v) => v > 0).length} parameter(s) set for ${activeTab.split(" ").slice(-1)[0]} — model will score YOUR values`
                : "ℹ️ All values are 0 — set parameters above then click Run Monitoring Cycle"}
            </div>
            <button className="btn-reset-params" onClick={resetDevice}>Reset This Device</button>
            <button className="btn-reset-params" onClick={resetAll}>Reset All</button>
            <button
              className="btn btn-primary"
              onClick={onRunWithParams}
              disabled={loading || !anyNonZero}
              style={{ padding: "8px 20px", fontSize: 12 }}
            >
              {loading
                ? <><div className="loading-spinner" />Scoring...</>
                : <>▶ Run With These Values</>}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
