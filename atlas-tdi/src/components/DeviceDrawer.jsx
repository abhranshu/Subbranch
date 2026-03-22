import { getScoreColor } from "../utils";
import { DEVICE_ICONS } from "../constants";

export default function DeviceDrawer({
  selectedDevice,
  setSelectedDevice,
  lastResults,
  drawerHistory,
  drawerAlerts,
  fetchAll,
  fetchDeviceList,
  addLog,
  showToast,
  API,
}) {
  if (!selectedDevice) return null;

  const d = selectedDevice;
  const meta = DEVICE_ICONS[d.name] || { icon: "📟", bg: "#E8EAF6", color: "#333" };
  const scoreColor = getScoreColor(d.trust_score);
  const lastR = lastResults[d.name];
  const shapColors = ["#FF9933", "#138808", "#000080", "#C62828", "#6A1B9A"];

  const handleDelete = async (e) => {
    e.stopPropagation();
    if (!window.confirm(`Remove "${d.name}" from the Trust Matrix? This cannot be undone.`)) return;
    try {
      const resp = await fetch(`${API}/api/devices/${encodeURIComponent(d.name)}`, { method: "DELETE" });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        const msg = typeof data.detail === "string" ? data.detail : (Array.isArray(data.detail) ? data.detail[0]?.msg || data.detail[0] : data.detail) || "Failed to delete";
        throw new Error(msg);
      }
      addLog(`[OK] Device "${d.name}" removed from Trust Matrix`);
      showToast(`Device "${d.name}" removed`, "🗑️");
      setSelectedDevice(null);
      await fetchAll();
      await fetchDeviceList();
    } catch (err) {
      showToast(`❌ ${err.message}`, "❌");
    }
  };

  return (
    <>
      <div className="drawer-overlay" onClick={() => setSelectedDevice(null)} />
      <div className="drawer-panel">
        <div className="drawer-header">
          <div className="drawer-icon" style={{ background: meta.bg, color: meta.color }}>{meta.icon}</div>
          <div>
            <div className="drawer-title">{d.name}</div>
            <div className="drawer-sub">{d.id} · {d.role} · {d.location}</div>
          </div>
          <button className="drawer-close" onClick={() => setSelectedDevice(null)}>✕</button>
        </div>

        <div className="drawer-body">
          {/* Trust Score */}
          <div className="drawer-section">
            <div className="drawer-section-title">Trust Score</div>
            <div className="drawer-score-big" style={{ color: scoreColor }}>
              {d.trust_score}<span style={{ fontSize: 22, opacity: 0.5 }}>/100</span>
            </div>
            <div style={{ marginTop: 6 }}>
              <div style={{ height: 10, background: "var(--warm-gray)", borderRadius: 5, overflow: "hidden" }}>
                <div style={{ height: "100%", width: `${d.trust_score}%`, background: scoreColor, borderRadius: 5, transition: "width 0.6s" }} />
              </div>
            </div>
            <div className="drawer-kv">
              <div className="drawer-kv-item"><div className="drawer-kv-label">Status</div><div className="drawer-kv-value">{d.status}</div></div>
              <div className="drawer-kv-item"><div className="drawer-kv-label">Last Updated</div><div className="drawer-kv-value" style={{ fontSize: 11 }}>{d.last_updated?.slice(0, 16) || "—"}</div></div>
              {lastR && (
                <>
                  <div className="drawer-kv-item"><div className="drawer-kv-label">ML Verdict</div><div className="drawer-kv-value" style={{ color: lastR.ml_verdict === "ANOMALY" ? "#C62828" : lastR.ml_verdict === "DRIFT" ? "#E65100" : "#138808" }}>{lastR.ml_verdict}</div></div>
                  <div className="drawer-kv-item"><div className="drawer-kv-label">IF Score</div><div className="drawer-kv-value">{lastR.anomaly_score}</div></div>
                  <div className="drawer-kv-item"><div className="drawer-kv-label">CUSUM</div><div className="drawer-kv-value">{lastR.cusum_value}</div></div>
                  <div className="drawer-kv-item"><div className="drawer-kv-label">Data Label</div><div className="drawer-kv-value" style={{ fontSize: 11 }}>{lastR.actual_label || "—"}</div></div>
                </>
              )}
            </div>
          </div>

          {/* SHAP Section */}
          {lastR?.shap && (
            <div className="drawer-section">
              <div className="drawer-section-title">SHAP Feature Importance</div>
              {lastR.top_feature && (
                <div style={{ fontSize: 11, color: "#8C7B6B", marginBottom: 10 }}>
                  ★ Top: <strong style={{ color: "#FF9933" }}>{lastR.top_feature}</strong> ({lastR.top_pct}%)
                </div>
              )}
              {Object.entries(lastR.shap).sort((a, b) => b[1] - a[1]).map(([feat, pct], i) => (
                <div className="drawer-shap-row" key={feat}>
                  <span className="drawer-shap-label">{feat}</span>
                  <div className="drawer-shap-bg">
                    <div className="drawer-shap-fill" style={{ width: `${pct}%`, background: shapColors[i % shapColors.length] }} />
                  </div>
                  <span className="drawer-shap-pct">{pct}%</span>
                </div>
              ))}
            </div>
          )}

          {/* History */}
          <div className="drawer-section">
            <div className="drawer-section-title">Score History ({drawerHistory.length} cycles)</div>
            {drawerHistory.length === 0 ? (
              <div style={{ fontSize: 12, color: "var(--text-light)", textAlign: "center", padding: "14px 0" }}>
                No history yet — run a monitoring cycle.
              </div>
            ) : (
              <div style={{ display: "flex", gap: 3, alignItems: "flex-end", height: 60, marginTop: 8 }}>
                {drawerHistory.slice(-20).map((h, i) => (
                  <div key={i} title={`Score: ${h.trust_score}`} style={{
                    flex: 1, minWidth: 8,
                    height: `${h.trust_score}%`,
                    background: h.trust_score >= 80 ? "#138808" : h.trust_score >= 40 ? "#FF9933" : "#C62828",
                    borderRadius: "2px 2px 0 0", opacity: 0.85,
                  }} />
                ))}
              </div>
            )}
          </div>

          {/* Alerts */}
          <div className="drawer-section">
            <div className="drawer-section-title">Recent Alerts ({drawerAlerts.length})</div>
            {drawerAlerts.length === 0 ? (
              <div style={{ fontSize: 12, color: "var(--text-light)", textAlign: "center", padding: "12px 0" }}>✅ No alerts for this device.</div>
            ) : drawerAlerts.map((alert) => (
              <div key={alert.id} className="drawer-alert-item" style={{ borderColor: alert.severity === "CRITICAL" ? "#C62828" : "#FF9933" }}>
                <div className="drawer-alert-title">{alert.threat}</div>
                <div className="drawer-alert-detail">{(alert.detail || "").slice(0, 110)}...</div>
                <div className="drawer-alert-time">{alert.timestamp} · {alert.severity}</div>
              </div>
            ))}
          </div>

          {/* Delete */}
          <div style={{ marginTop: 24, paddingTop: 16, borderTop: "1px solid var(--border)" }}>
            <button type="button" className="btn-delete-device" onClick={handleDelete}>
              🗑️ Remove device from Trust Matrix
            </button>
          </div>
        </div>
      </div>
    </>
  );
}
