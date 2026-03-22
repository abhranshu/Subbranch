export default function Navbar({ tab, setTab, cycleCount, dbStatus }) {
  const tabs = [
    { key: "dashboard", label: "Dashboard", icon: "◈" },
    { key: "alerts",    label: "Alerts",    icon: "⚠" },
    { key: "analytics", label: "Analytics", icon: "↗" },
    { key: "database",  label: "Database",  icon: "⊞" },
  ];

  return (
    <>
      <div className="flag-strip" />
      <nav className="navbar">
        <div className="navbar-brand">
          <div className="emblem">⚔️</div>
          <div className="brand-text">
            <h1>ATLAS-TDI</h1>
            <p>Indian Army · IoT Defense Command</p>
          </div>
        </div>

        <div className="navbar-center">
          {tabs.map(({ key, label, icon }) => (
            <button
              key={key}
              className={`nav-tab${tab === key ? " active" : ""}`}
              onClick={() => setTab(key)}
            >
              <span style={{ marginRight: 4, opacity: 0.7, fontSize: 10 }}>{icon}</span>
              {label}
            </button>
          ))}
        </div>

        <div className="navbar-right">
          {/* DB Status */}
          <div style={{
            display: "flex", alignItems: "center", gap: 6,
            padding: "5px 12px", borderRadius: 20,
            fontSize: 10, fontWeight: 700, letterSpacing: "1px",
            border: "1px solid rgba(255,255,255,0.06)",
            background: "rgba(255,255,255,0.04)",
            fontFamily: "var(--font-data)",
            color: dbStatus === "connected" ? "var(--status-ok)"
                 : dbStatus === "error"     ? "var(--status-crit)"
                 : "var(--text-muted)",
          }}>
            <span style={{
              width: 6, height: 6, borderRadius: "50%", display: "inline-block",
              background: dbStatus === "connected" ? "var(--status-ok)"
                        : dbStatus === "error"     ? "var(--status-crit)"
                        : "var(--text-muted)",
              boxShadow: dbStatus === "connected" ? "0 0 6px var(--status-ok)"
                       : dbStatus === "error"     ? "0 0 6px var(--status-crit)"
                       : "none",
            }} />
            {dbStatus === "connected" ? "DB ONLINE" : dbStatus === "error" ? "DB OFFLINE" : "CHECKING"}
          </div>

          <div className="status-pill">
            <span className="status-dot" />
            ONLINE · CYC-{cycleCount.toString().padStart(4, "0")}
          </div>
        </div>
      </nav>

      <div className="ticker">
        <span className="ticker-inner">
          ◆ &nbsp;ATLAS-TDI DEFENSE NETWORK&nbsp; ◆ &nbsp;
          ISOLATION FOREST ML: ACTIVE&nbsp; ◆ &nbsp;
          CUSUM DRIFT DETECTION: ACTIVE&nbsp; ◆ &nbsp;
          SHAP EXPLAINABILITY: ENABLED&nbsp; ◆ &nbsp;
          CLASSIFICATION: TOP SECRET&nbsp; ◆ &nbsp;
          AUTHORIZED PERSONNEL ONLY&nbsp; ◆ &nbsp;
          IoT TRUST &amp; DRIFT INTELLIGENCE&nbsp; ◆ &nbsp;
          Indian Army · भारतीय सेना&nbsp; ◆ &nbsp;
          CYCLES: {cycleCount}&nbsp; ◆ &nbsp;
        </span>
      </div>
    </>
  );
}
