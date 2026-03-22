export default function Sidebar({ tab, setTab, cycleCount, dbStatus, devices, alerts, stats, threatText, threatClass }) {
  const navItems = [
    { key: "dashboard", icon: "◈", label: "Dashboard" },
    { key: "alerts",    icon: "⚠", label: "Alerts" },
    { key: "analytics", icon: "↗", label: "Analytics" },
    { key: "database",  icon: "⊞", label: "Database" },
  ];

  const avgTrust = stats?.avg_trust_score || 90;
  const anomalyCount = devices.filter(d => d.trust_score < 40).length;

  return (
    <aside className="sidebar">
      {/* Brand */}
      <div className="sidebar-brand">
        <div className="sidebar-emblem">⚔️</div>
        <div>
          <div className="sidebar-title">ATLAS-TDI</div>
          <div className="sidebar-sub">STRATCOM · SECTOR-7G</div>
        </div>
      </div>

      {/* Ticker line */}
      <div className="sidebar-status-line">
        <span className="sidebar-pulse" />
        <span style={{ fontSize: 9, color: "var(--status-ok)", fontFamily: "var(--font-data)", letterSpacing: 1 }}>
          ACTIVE
        </span>
      </div>

      {/* Nav */}
      <nav className="sidebar-nav">
        <div className="sidebar-nav-label">NAVIGATION</div>
        {navItems.map(({ key, icon, label }) => (
          <button
            key={key}
            className={`sidebar-nav-item${tab === key ? " active" : ""}`}
            onClick={() => setTab(key)}
          >
            <span className="sidebar-nav-icon">{icon}</span>
            <span className="sidebar-nav-label-text">{label}</span>
            {key === "alerts" && alerts.length > 0 && (
              <span className="sidebar-badge">{alerts.length}</span>
            )}
          </button>
        ))}
      </nav>

      {/* Divider */}
      <div className="sidebar-divider" />

      {/* Quick Stats */}
      <div className="sidebar-stats">
        <div className="sidebar-stats-label">LIVE TELEMETRY</div>

        <div className="sidebar-stat-row">
          <span className="sidebar-stat-key">Active Devices</span>
          <span className="sidebar-stat-val" style={{ color: "var(--accent)" }}>{devices.length}</span>
        </div>
        <div className="sidebar-stat-row">
          <span className="sidebar-stat-key">Trusted</span>
          <span className="sidebar-stat-val" style={{ color: "var(--status-ok)" }}>
            {devices.filter(d => d.trust_score >= 80).length}
          </span>
        </div>
        <div className="sidebar-stat-row">
          <span className="sidebar-stat-key">Anomaly Rate</span>
          <span className="sidebar-stat-val" style={{ color: anomalyCount > 0 ? "var(--status-warn)" : "var(--status-ok)" }}>
            {devices.length > 0 ? ((anomalyCount / devices.length) * 100).toFixed(1) : "0.0"}%
          </span>
        </div>
        <div className="sidebar-stat-row">
          <span className="sidebar-stat-key">Avg Trust</span>
          <span className="sidebar-stat-val">{avgTrust}</span>
        </div>
        <div className="sidebar-stat-row">
          <span className="sidebar-stat-key">Cycles Run</span>
          <span className="sidebar-stat-val" style={{ color: "var(--accent)" }}>{cycleCount}</span>
        </div>

        {/* Threat Level */}
        <div className="sidebar-threat">
          <div className="sidebar-threat-label">THREAT LEVEL</div>
          <div className={`sidebar-threat-value ${threatClass}`}>{threatText}</div>
        </div>
      </div>

      {/* Divider */}
      <div className="sidebar-divider" />

      {/* DB Status */}
      <div className="sidebar-db">
        <span style={{
          width: 6, height: 6, borderRadius: "50%", display: "inline-block", flexShrink: 0,
          background: dbStatus === "connected" ? "var(--status-ok)" : dbStatus === "error" ? "var(--status-crit)" : "var(--text-muted)",
          boxShadow: dbStatus === "connected" ? "0 0 6px var(--status-ok)" : "none",
        }} />
        <span style={{ fontFamily: "var(--font-data)", fontSize: 9, letterSpacing: 1, color: dbStatus === "connected" ? "var(--status-ok)" : "var(--text-muted)" }}>
          {dbStatus === "connected" ? "SUPABASE ONLINE" : dbStatus === "error" ? "SUPABASE OFFLINE" : "CHECKING..."}
        </span>
      </div>

      {/* Operator Badge */}
      <div className="sidebar-operator">
        <div className="sidebar-operator-icon">👤</div>
        <div>
          <div className="sidebar-operator-name">OPERATOR_09</div>
          <div className="sidebar-operator-rank">LEVEL 4 CLEARANCE</div>
        </div>
      </div>
    </aside>
  );
}
