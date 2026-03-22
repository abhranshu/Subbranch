import { getScoreColor } from "../utils";

export default function DatabaseTab({ alerts }) {
  return (
    <>
      <div className="section-title">
        <h3>Alert Database Log</h3>
        <div className="section-line" />
        <span className="section-pill">{alerts.length} RECORDS</span>
      </div>
      {alerts.length === 0 ? (
        <div className="empty">No alerts in database yet. Simulate an attack to generate records.</div>
      ) : (
        <div className="card">
          <div className="db-table-wrap">
            <table className="db-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Device</th>
                  <th>Threat</th>
                  <th>Drift Type</th>
                  <th>Severity</th>
                  <th>Score</th>
                  <th>IF Score</th>
                  <th>CUSUM</th>
                  <th>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {alerts.map((a, i) => (
                  <tr key={a.id}>
                    <td style={{ color: "#8C7B6B" }}>{i + 1}</td>
                    <td style={{ fontWeight: 700, color: "#0D2137" }}>{a.device_name}</td>
                    <td style={{ color: "#C62828", fontWeight: 600 }}>{a.threat}</td>
                    <td style={{ color: "#6A1B9A" }}>{a.drift_type}</td>
                    <td>
                      <span className={a.severity === "CRITICAL" ? "db-sev-crit" : "db-sev-high"}>
                        {a.severity}
                      </span>
                    </td>
                    <td style={{ fontFamily: "Cinzel", fontWeight: 700, color: getScoreColor(a.score) }}>
                      {a.score}
                    </td>
                    <td>{a.anomaly_score}</td>
                    <td>{a.cusum_value}</td>
                    <td style={{ color: "#8C7B6B", fontSize: 11 }}>{a.timestamp}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  );
}
