import { useEffect, useRef, useState } from "react";

function TimelineChart({ history, deviceName }) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current || !history.length) return;
    if (chartRef.current) chartRef.current.destroy();

    const labels = history.map((_, i) => `C${i + 1}`);
    const scores = history.map((h) => h.trust_score);
    const anoms = history.map((h) => (h.anomaly_score * 100).toFixed(1));

    chartRef.current = new window.Chart(canvasRef.current, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Trust Score",
            data: scores,
            borderColor: "#4DA3FF",
            backgroundColor: "rgba(77,163,255,0.08)",
            fill: true,
            tension: 0.4,
            pointBackgroundColor: scores.map((s) =>
              s < 20 ? "#FF3B3B" : s < 60 ? "#FFB020" : "#00E676"
            ),
            pointRadius: 5,
            pointHoverRadius: 7,
            borderWidth: 2.5,
          },
          {
            label: "IF Score ×100",
            data: anoms,
            borderColor: "#FFB020",
            borderDash: [5, 5],
            tension: 0.4,
            fill: false,
            pointRadius: 3,
            borderWidth: 1.5,
          },
        ],
      },
      options: {
        responsive: true,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { labels: { font: { size: 11 }, color: "rgba(255,255,255,0.6)" } },
          tooltip: {
            backgroundColor: "rgba(17,22,29,0.95)",
            titleColor: "#4DA3FF",
            bodyColor: "rgba(255,255,255,0.8)",
            borderColor: "rgba(255,255,255,0.08)",
            borderWidth: 1,
          },
        },
        scales: {
          y: {
            min: 0, max: 105,
            grid: { color: "rgba(255,255,255,0.04)" },
            ticks: { color: "rgba(255,255,255,0.4)", font: { size: 10 } },
          },
          x: {
            grid: { display: false },
            ticks: { color: "rgba(255,255,255,0.4)", font: { size: 10 } },
          },
        },
      },
    });

    return () => { if (chartRef.current) chartRef.current.destroy(); };
  }, [history, deviceName]);

  if (!history.length)
    return <div className="empty">Run monitoring cycles to see timeline</div>;

  return <canvas ref={canvasRef} height={220} />;
}

function ShapPanel({ lastResults, deviceList }) {
  const [selected, setSelected] = useState(deviceList[0] || "");
  const result = lastResults[selected];
  const shap = result?.shap || null;
  const shapeColors = ["#4DA3FF", "#00E676", "#FFB020", "#FF3B3B", "#C678DD"];

  return (
    <div>
      <select
        className="shap-device-select"
        value={selected}
        onChange={(e) => setSelected(e.target.value)}
      >
        {deviceList.map((d) => (
          <option key={d} value={d}>{d}</option>
        ))}
      </select>

      {shap ? (
        <>
          <div style={{ marginBottom: 10 }}>
            <span className="ml-chip chip-info" style={{ marginRight: 6 }}>IF: {result.ml_verdict}</span>
            <span className="ml-chip chip-anomaly" style={{ marginRight: 6 }}>Score: {result.anomaly_score}</span>
            <span className="ml-chip chip-drift">CUSUM: {result.cusum_value}</span>
          </div>
          {Object.entries(shap)
            .sort((a, b) => b[1] - a[1])
            .map(([feat, pct], i) => (
              <div className="shap-row" key={feat}>
                <span className="shap-label">{feat}</span>
                <div className="shap-bar-bg">
                  <div className="shap-bar-fill" style={{ width: `${pct}%`, background: shapeColors[i % shapeColors.length], opacity: 0.85 }} />
                </div>
                <span className="shap-pct" style={{ color: shapeColors[i % shapeColors.length] }}>{pct}%</span>
              </div>
            ))}
          <p style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 10, lineHeight: 1.5 }}>
            ★ Top contributor: <strong style={{ color: "var(--accent)" }}>{result.top_feature}</strong>{" "}
            ({result.top_pct}% of anomaly score)
          </p>
        </>
      ) : (
        <div className="shap-empty"><p>🔬 Run a cycle to see feature contributions</p></div>
      )}
    </div>
  );
}

function MLStatsPanel({ stats }) {
  if (!stats) return <div className="empty">Loading...</div>;
  const rows = [
    ["Model", stats.ml_model],
    ["Drift Detect", stats.drift_detection],
    ["Explainability", stats.explainability],
    ["Trees", stats.n_estimators],
    ["Contamination", `${(stats.contamination * 100)?.toFixed(0)}%`],
    ["Features", stats.features],
    ["Cycles Run", stats.cycles_run],
    ["Total Alerts", stats.total_alerts],
    ["Critical", stats.critical_alerts],
    ["Avg Score", stats.avg_trust_score],
  ];
  return (
    <div className="ml-stats-grid">
      {rows.map(([k, v]) => (
        <div className="ml-stat-row" key={k}>
          <span className="ml-stat-key">{k}</span>
          <span className="ml-stat-val">{v}</span>
        </div>
      ))}
    </div>
  );
}

export default function AnalyticsTab({ deviceList, history, selDevice, setSelDevice, fetchHistory, lastResults, stats }) {
  return (
    <>
      <div className="section-title">
        <h3>Trust Score Timeline</h3>
        <div className="section-line" />
        <span className="section-pill">ANALYTICS</span>
      </div>
      <div className="two-col">
        <div className="card">
          <div className="card-title">Trust Score Timeline</div>
          <select
            className="shap-device-select"
            value={selDevice}
            onChange={(e) => {
              setSelDevice(e.target.value);
              fetchHistory(e.target.value);
            }}
          >
            {deviceList.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
          <TimelineChart history={history} deviceName={selDevice} />
        </div>

        <div className="card">
          <div className="card-title">SHAP Feature Contributions</div>
          <ShapPanel lastResults={lastResults} deviceList={deviceList} />
        </div>
      </div>

      <div className="section-title" style={{ marginTop: 4 }}>
        <h3>ML Model Statistics</h3>
        <div className="section-line" />
        <span className="section-pill">ENGINE</span>
      </div>
      <div className="card">
        <div className="card-title">Model Configuration</div>
        <MLStatsPanel stats={stats} />
      </div>
    </>
  );
}
