import { useEffect, useRef } from "react";

function getLogClass(log) {
  if (log.includes("[CRITICAL]")) return "log-critical";
  if (log.includes("[PHASE]"))    return "log-phase";
  if (log.includes("[DETECT]"))   return "log-detect";
  if (log.includes("[TRUST]"))    return "log-trust";
  if (log.includes("[OK]"))       return "log-success";
  return "log-normal";
}

function getLogPrefix(log) {
  if (log.includes("[CRITICAL]")) return "!";
  if (log.includes("[PHASE]"))    return "~";
  if (log.includes("[DETECT]"))   return "⚑";
  if (log.includes("[TRUST]"))    return "T";
  if (log.includes("[OK]"))       return "✓";
  return "·";
}

export default function Terminal({ logs, attackProgress, isAttacking }) {
  const logsEndRef = useRef(null);

  useEffect(() => {
    if (logsEndRef.current) {
      logsEndRef.current.scrollTop = logsEndRef.current.scrollHeight;
    }
  }, [logs]);

  const now = new Date();
  const ts = now.toLocaleTimeString("en-GB");

  return (
    <div className="terminal-wrapper">
      <div className="section-title">
        <h3>Live System Logs</h3>
        <div className="section-line" />
        <span className="section-pill" style={isAttacking ? { color: "var(--status-crit)", borderColor: "rgba(255,59,59,0.4)", background: "rgba(255,59,59,0.1)" } : {}}>
          {isAttacking ? "⚠ ATTACK IN PROGRESS" : "MONITOR"}
        </span>
      </div>

      <div className="terminal-box">
        <div className="terminal-header">
          <div className="terminal-title">
            <span className="terminal-title-dot" />
            ATLAS-TDI · LIVE_SYSTEM_LOGS
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <span style={{ fontFamily: "var(--font-data)", fontSize: 9, color: "var(--text-muted)", letterSpacing: 1 }}>
              {ts}
            </span>
            <div className="terminal-dots">
              <div className="terminal-dot" style={{ background: "rgba(255,59,59,0.5)" }} />
              <div className="terminal-dot" style={{ background: "rgba(255,176,32,0.5)" }} />
              <div className="terminal-dot" style={{ background: "rgba(0,230,118,0.5)" }} />
            </div>
          </div>
        </div>

        {isAttacking && (
          <div className="attack-progress-wrap">
            <div className="attack-progress-label">
              <span>ATTACK SEQUENCE RUNNING</span>
              <span>{attackProgress}%</span>
            </div>
            <div className="attack-progress-bar-bg">
              <div className="attack-progress-bar-fill" style={{ width: `${attackProgress}%` }} />
            </div>
          </div>
        )}

        <div className="terminal-logs" ref={logsEndRef}>
          {logs.map((log, i) => (
            <div key={i} className="terminal-log-row">
              <span className="terminal-timestamp">
                [{new Date().toLocaleTimeString("en-GB")}]
              </span>
              <span
                style={{
                  color: "var(--text-muted)",
                  fontFamily: "var(--font-data)",
                  fontSize: 10,
                  flexShrink: 0,
                  width: 12,
                }}
              >
                {getLogPrefix(log)}
              </span>
              <span className={`terminal-log-text ${getLogClass(log)}`}>{log}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
