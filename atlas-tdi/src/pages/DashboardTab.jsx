import { DEVICE_ICONS } from "../constants";
import { getScoreColor, getCardClass, getBadge } from "../utils";
import Terminal from "../components/Terminal";
import ParamPanel from "../components/ParamPanel";
import DeviceDrawer from "../components/DeviceDrawer";
import AddDeviceModal from "../components/AddDeviceModal";

export default function DashboardTab({
  devices, alerts, stats,
  deviceList, deviceFilter, setDeviceFilter,
  lastResults, selectedDevice, setSelectedDevice,
  drawerHistory, drawerAlerts,
  termLogs, isAttacking, attackProgress,
  manualParams, setManualParams,
  loading,
  setTab,
  fetchAll, fetchDeviceList, fetchHistory,
  addLog, showToast,
  runWithParams, deleteDevice,
  addDeviceOpen, setAddDeviceOpen,
  newDevName, setNewDevName,
  newDevRole, setNewDevRole,
  newDevLoc, setNewDevLoc,
  addDevLoading,
  addDevice,
  API,
}) {
  const filteredDevices = devices.filter((d) =>
    deviceFilter === "trusted"  ? d.trust_score >= 80  :
    deviceFilter === "atrisk"   ? d.trust_score < 80   :
    deviceFilter === "critical" ? d.trust_score < 20   : true
  );

  const avgTrust = stats?.avg_trust_score || 90;

  return (
    <>
      {/* ── Network Overview Stats ─────────────────────────────── */}
      <div className="section-title">
        <h3>Network Overview</h3>
        <div className="section-line" />
        <span className="section-pill">LIVE</span>
      </div>

      <div className="stats-grid" style={{ marginBottom: 20 }}>
        <div
          className={`stat-card navy${deviceFilter === "all" ? " active-filter" : ""}`}
          onClick={() => setDeviceFilter("all")}
        >
          <div className="stat-label">Total Devices</div>
          <div className="stat-value" style={{ color: "var(--accent)" }}>{devices.length}</div>
          <div className="stat-sub">Click to show all</div>
        </div>

        <div
          className={`stat-card green${deviceFilter === "trusted" ? " active-filter" : ""}`}
          onClick={() => setDeviceFilter("trusted")}
        >
          <div className="stat-label">Trusted</div>
          <div className="stat-value" style={{ color: "var(--status-ok)" }}>
            {devices.filter((d) => d.trust_score >= 80).length}
          </div>
          <div className="stat-sub">Score ≥ 80</div>
        </div>

        <div
          className={`stat-card red${deviceFilter === "critical" ? " active-filter" : ""}`}
          onClick={() => setDeviceFilter("critical")}
        >
          <div className="stat-label">Critical</div>
          <div className="stat-value" style={{ color: "var(--status-crit)" }}>
            {devices.filter((d) => d.trust_score < 20).length}
          </div>
          <div className="stat-sub">Score &lt; 20</div>
        </div>

        <div
          className="stat-card saffron"
          onClick={() => setTab("alerts")}
          style={{ cursor: "pointer" }}
        >
          <div className="stat-label">Alerts</div>
          <div className="stat-value" style={{ color: "var(--status-warn)" }}>{alerts.length}</div>
          <div className="stat-sub">Click to view feed</div>
        </div>

        <div
          className={`stat-card gold${deviceFilter === "atrisk" ? " active-filter" : ""}`}
          onClick={() => setDeviceFilter("atrisk")}
        >
          <div className="stat-label">Avg Trust</div>
          <div className="stat-value" style={{ color: getScoreColor(avgTrust) }}>
            {avgTrust}
          </div>
          <div className="stat-sub">Network score</div>
        </div>
      </div>

      {/* ── Live System Terminal ───────────────────────────────── */}
      <Terminal logs={termLogs} attackProgress={attackProgress} isAttacking={isAttacking} />

      {/* ── Manual Parameter Input ─────────────────────────────── */}
      <ParamPanel
        deviceList={deviceList}
        manualParams={manualParams}
        setManualParams={setManualParams}
        onRunWithParams={runWithParams}
        loading={loading}
      />

      {/* ── Device Trust Matrix Header ─────────────────────────── */}
      <div className="section-title">
        <h3>Device Trust Matrix</h3>
        <div className="section-line" />
        <span className="section-pill">ML ACTIVE</span>
        <button
          className="btn-add-device"
          style={{ marginLeft: "auto" }}
          onClick={() => setAddDeviceOpen(true)}
        >
          ＋ Add Device
        </button>
      </div>

      {/* ── Filter Bar ────────────────────────────────────────── */}
      <div className="filter-bar">
        <span className="filter-label">FILTER:</span>
        {[
          ["all",      "All"],
          ["trusted",  "Trusted ≥80"],
          ["atrisk",   "At Risk <80"],
          ["critical", "Critical <20"],
        ].map(([key, label]) => (
          <button
            key={key}
            className={`filter-chip${deviceFilter === key ? " active" : ""}`}
            onClick={() => setDeviceFilter(key)}
          >
            {label}
          </button>
        ))}
        {deviceFilter !== "all" && (
          <span style={{ fontSize: 10, color: "var(--text-muted)", marginLeft: 4, fontFamily: "var(--font-data)" }}>
            — {filteredDevices.length} device(s)
          </span>
        )}
      </div>

      {/* ── Device Cards ──────────────────────────────────────── */}
      <div className="devices-grid">
        {filteredDevices.length === 0 && (
          <div className="empty" style={{ gridColumn: "1/-1" }}>
            <div style={{ fontSize: 32, marginBottom: 8 }}>📭</div>
            No devices match this filter.
          </div>
        )}

        {filteredDevices.map((device) => {
          const meta      = DEVICE_ICONS[device.name] || { icon: "📟", bg: "#E8EAF6", color: "#333" };
          const cardClass = getCardClass(device.trust_score);
          const [bc, bl]  = getBadge(device.trust_score);
          const scoreColor = getScoreColor(device.trust_score);
          const lastR     = lastResults[device.name];
          const isAnomaly = lastR?.ml_verdict === "ANOMALY";
          const isSelected = selectedDevice?.name === device.name;

          return (
            <div
              key={device.name}
              className={`device-card ${cardClass}${isAnomaly ? " anomaly" : ""}${isSelected ? " active-filter" : ""}`}
              onClick={() => {
                setSelectedDevice(device);
                fetchHistory(device.name);
              }}
              title="Click to view device details"
            >
              <div className="device-header">
                <div
                  className="device-icon"
                  style={{
                    background: "rgba(255,255,255,0.04)",
                    border: "1px solid rgba(255,255,255,0.06)",
                    fontSize: 20,
                  }}
                >
                  {meta.icon}
                </div>
                <div className="device-info">
                  <div className="device-id">{device.id}</div>
                  <div className="device-name">{device.name}</div>
                  <div className="device-loc">📍 {device.location}</div>
                </div>
                <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 6 }}>
                  <span className={`status-badge ${bc}`}>{bl}</span>
                  <button
                    type="button"
                    className="device-delete-btn"
                    title="Remove device"
                    onClick={(e) => deleteDevice(device.name, e)}
                    aria-label={`Delete ${device.name}`}
                  >
                    🗑
                  </button>
                </div>
              </div>

              {/* Score */}
              <div className="score-section">
                <div className="score-row">
                  <div>
                    <div className="score-number" style={{ color: scoreColor }}>{device.trust_score}</div>
                    <div className="score-label">/ 100 TRUST</div>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    <div style={{ fontSize: 10, color: "var(--text-muted)", fontFamily: "var(--font-data)" }}>
                      Role: {device.role}
                    </div>
                    {lastR && (
                      <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 2, fontFamily: "var(--font-data)" }}>
                        IF: {lastR.anomaly_score}
                      </div>
                    )}
                  </div>
                </div>
                <div className="score-bar-bg">
                  <div
                    className="score-bar-fill"
                    style={{
                      width: `${device.trust_score}%`,
                      background: scoreColor,
                      boxShadow: `0 0 6px ${scoreColor}40`,
                    }}
                  />
                </div>
              </div>

              {/* ML Chips */}
              {lastR && (
                <div className="ml-row">
                  <span className={`ml-chip ${lastR.ml_verdict === "ANOMALY" ? "chip-anomaly" : lastR.ml_verdict === "DRIFT" ? "chip-drift" : "chip-normal"}`}>
                    IF: {lastR.ml_verdict}
                  </span>
                  {lastR.self_heal_active && <span className="ml-chip chip-heal">Self-Heal</span>}
                  <span className="ml-chip chip-info">CUSUM: {lastR.cusum_value}</span>
                  {lastR.shap && (
                    <span className="ml-chip chip-shap">↑ {lastR.top_feature?.split(" ")[0]} {lastR.top_pct}%</span>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* ── Device Detail Drawer ──────────────────────────────── */}
      <DeviceDrawer
        selectedDevice={selectedDevice}
        setSelectedDevice={setSelectedDevice}
        lastResults={lastResults}
        drawerHistory={drawerHistory}
        drawerAlerts={drawerAlerts}
        fetchAll={fetchAll}
        fetchDeviceList={fetchDeviceList}
        addLog={addLog}
        showToast={showToast}
        API={API}
      />

      {/* ── Add Device Modal ──────────────────────────────────── */}
      <AddDeviceModal
        addDeviceOpen={addDeviceOpen}
        setAddDeviceOpen={setAddDeviceOpen}
        newDevName={newDevName} setNewDevName={setNewDevName}
        newDevRole={newDevRole} setNewDevRole={setNewDevRole}
        newDevLoc={newDevLoc}   setNewDevLoc={setNewDevLoc}
        addDevLoading={addDevLoading}
        onSubmit={addDevice}
      />
    </>
  );
}
