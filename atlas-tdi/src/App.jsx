import { useState, useEffect, useRef, useCallback } from "react";
import { API } from "./constants";
import { getThreatLevel } from "./utils";
import Sidebar from "./components/Sidebar";
import Footer from "./components/Footer";
import Toast from "./components/Toast";
import DashboardTab from "./pages/DashboardTab";
import AlertsTab from "./pages/AlertsTab";
import AnalyticsTab from "./pages/AnalyticsTab";
import DatabaseTab from "./pages/DatabaseTab";

export default function App() {
  const [tab, setTab] = useState("dashboard");
  const [devices, setDevices] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [stats, setStats] = useState(null);
  const [deviceList, setDeviceList] = useState([]);
  const [history, setHistory] = useState([]);
  const [selDevice, setSelDevice] = useState("");
  const [attackTarget, setAttackTarget] = useState("none");
  const [loading, setLoading] = useState(false);
  const [lastResults, setLastResults] = useState({});
  const [toast, setToast] = useState(null);
  const [cycleCount, setCycleCount] = useState(0);
  const [manualParams, setManualParams] = useState({});
  const [backendOk, setBackendOk] = useState(true);
  const [addDeviceOpen, setAddDeviceOpen] = useState(false);
  const [newDevName, setNewDevName] = useState("");
  const [newDevRole, setNewDevRole] = useState("SENSOR");
  const [newDevLoc, setNewDevLoc] = useState("");
  const [addDevLoading, setAddDevLoading] = useState(false);
  const [dbStatus, setDbStatus] = useState("checking");
  const [deviceFilter, setDeviceFilter] = useState("all");
  const [selectedDevice, setSelectedDevice] = useState(null);
  const [drawerHistory, setDrawerHistory] = useState([]);
  const [drawerAlerts, setDrawerAlerts] = useState([]);

  // Terminal state
  const [termLogs, setTermLogs] = useState([
    "[OK] ATLAS-TDI system initialized...",
    "[OK] ML engine ready · Isolation Forest active",
  ]);
  const [isAttacking, setIsAttacking] = useState(false);
  const [attackProgress, setAttackProgress] = useState(0);
  const attackIntervalRef = useRef(null);

  const addLog = (msg) => setTermLogs((prev) => [...prev.slice(-80), msg]);

  const showToast = (msg, icon = "🛡️") => {
    setToast({ msg, icon });
    setTimeout(() => setToast(null), 3500);
  };

  // ── Fetch helpers ──────────────────────────────────────────────
  const fetchAll = useCallback(async () => {
    try {
      const [d, a, s] = await Promise.all([
        fetch(`${API}/api/devices`, { mode: "cors" }).then((r) => r.json()),
        fetch(`${API}/api/alerts`, { mode: "cors" }).then((r) => r.json()),
        fetch(`${API}/api/stats`, { mode: "cors" }).then((r) => r.json()),
      ]);
      setDevices(d);
      setAlerts(a);
      setStats(s);
      setBackendOk(true);
    } catch (e) {
      console.error("fetchAll error:", e);
      setBackendOk(false);
    }
  }, []);

  const fetchDeviceList = useCallback(async () => {
    try {
      const list = await fetch(`${API}/api/devices/list`).then((r) => r.json());
      setDeviceList(list);
      if (!selDevice && list.length) setSelDevice(list[0]);
    } catch {}
  }, [selDevice]);

  const fetchHistory = useCallback(async (device) => {
    if (!device) return;
    try {
      const h = await fetch(
        `${API}/api/history/${encodeURIComponent(device)}`
      ).then((r) => r.json());
      setHistory(h);
    } catch {}
  }, []);

  // Open device drawer and load its history + alerts
  const openDeviceDrawer = async (device) => {
    setSelectedDevice(device);
    setDrawerHistory([]);
    setDrawerAlerts([]);
    try {
      const [hist, alrt] = await Promise.all([
        fetch(`${API}/api/history/${encodeURIComponent(device.name)}`, { mode: "cors" }).then((r) => r.json()),
        fetch(`${API}/api/alerts?limit=50`, { mode: "cors" }).then((r) => r.json()),
      ]);
      setDrawerHistory(hist);
      setDrawerAlerts((alrt || []).filter((a) => a.device_name === device.name).slice(0, 5));
    } catch {}
  };

  // Check DB on mount
  useEffect(() => {
    const checkDb = async () => {
      try {
        const resp = await fetch(`${API}/api/devices`, { mode: "cors" });
        setDbStatus(resp.ok ? "connected" : "error");
      } catch {
        setDbStatus("error");
      }
    };
    checkDb();
  }, []);

  useEffect(() => { fetchAll(); fetchDeviceList(); }, []);
  useEffect(() => { fetchHistory(selDevice); }, [selDevice]);

  // ── Attack Sequence ────────────────────────────────────────────
  const startAttackSequence = (targetName) => {
    if (isAttacking) return;
    setIsAttacking(true);
    setAttackProgress(0);
    addLog(`[CRITICAL] Attack sequence initiated on: ${targetName}`);
    addLog(`[PHASE] Reconnaissance — scanning open ports...`);

    let progress = 0;
    attackIntervalRef.current = setInterval(() => {
      progress += 2;
      setAttackProgress(progress);
      if (progress === 20) addLog("[PHASE] Exploitation — injecting malicious payload...");
      if (progress === 40) addLog("[PHASE] Lateral movement — probing adjacent nodes...");
      if (progress === 60) addLog("[PHASE] C2 — establishing command & control handshake...");
      if (progress === 80) addLog("[PHASE] Persistence — writing backdoor to flash memory...");
      if (progress === 95) addLog("[DETECT] Isolation Forest anomaly score threshold exceeded!");
      if (progress >= 100) {
        clearInterval(attackIntervalRef.current);
        setIsAttacking(false);
        addLog(`[TRUST] Trust score penalty applied to ${targetName}`);
        addLog("[OK] CUSUM drift flag raised — alert logged to database");
      }
    }, 80);
  };

  // ── Run Monitoring Cycle ───────────────────────────────────────
  const runCycleWithLogs = async () => {
    const isAttack = attackTarget !== "none";
    if (isAttack) startAttackSequence(attackTarget);
    else addLog("[OK] Running normal monitoring cycle...");

    setLoading(true);
    try {
      const body = { attack_device: attackTarget === "none" ? null : attackTarget };
      const res = await fetch(`${API}/api/cycle`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }).then((r) => r.json());

      setCycleCount(res.cycle);
      const resultMap = {};
      res.results.forEach((r) => { resultMap[r.device] = r; });
      setLastResults(resultMap);

      await fetchAll();
      if (selDevice) await fetchHistory(selDevice);

      const anomalies = res.results.filter((r) => r.is_anomaly || r.cusum_drift);
      if (anomalies.length > 0) {
        anomalies.forEach((r) => {
          addLog(`[DETECT] ${r.device} — ${r.alert_threat || "ANOMALY DETECTED"}`);
          addLog(`[TRUST] Score: ${r.trust_score}/100 · IF: ${r.anomaly_score} · CUSUM: ${r.cusum_value}`);
        });
        showToast(`⚠ ${anomalies.length} threat(s) detected!`, "🚨");
      } else {
        res.results.forEach((r) => addLog(`[OK] ${r.device} — NORMAL · score ${r.trust_score}/100`));
        showToast("All systems nominal", "✅");
      }
    } catch {
      addLog("[CRITICAL] Backend unreachable — start backend.py");
      showToast("Backend unreachable — start backend.py", "❌");
    }
    setLoading(false);
  };

  // ── Run Cycle with Manual Params ───────────────────────────────
  const runWithParams = async () => {
    const activeParams = {};
    Object.entries(manualParams).forEach(([device, params]) => {
      const nonZero = Object.fromEntries(Object.entries(params).filter(([, v]) => v > 0));
      if (Object.keys(nonZero).length > 0) activeParams[device] = nonZero;
    });

    const targetDevices = Object.keys(activeParams);
    addLog(`[PHASE] Manual parameter cycle initiated for ${targetDevices.length} device(s)`);
    targetDevices.forEach((dev) => {
      const paramList = Object.entries(activeParams[dev]).map(([k, v]) => `${k}=${v}`).join(", ");
      addLog(`[PHASE] ${dev} → ${paramList}`);
    });
    addLog("[OK] Sending values to Isolation Forest model...");

    setLoading(true);
    try {
      const body = { attack_device: null, manual_params: activeParams };
      const resp = await fetch(`${API}/api/cycle`, {
        method: "POST",
        mode: "cors",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!resp.ok) {
        const errText = await resp.text();
        throw new Error(`Server error ${resp.status}: ${errText}`);
      }
      const res = await resp.json();
      setCycleCount(res.cycle);
      const resultMap = {};
      res.results.forEach((r) => { resultMap[r.device] = r; });
      setLastResults(resultMap);

      await fetchAll();
      if (selDevice) await fetchHistory(selDevice);

      const anomalies = res.results.filter((r) => r.is_anomaly || r.cusum_drift);
      res.results.forEach((r) => {
        const isManual = targetDevices.includes(r.device);
        if (r.is_anomaly || r.cusum_drift) {
          addLog(`[DETECT] ${r.device} — ${r.alert_threat || "ANOMALY DETECTED"}${isManual ? " [MANUAL INPUT]" : ""}`);
          addLog(`[TRUST] Score: ${r.trust_score}/100 · IF: ${r.anomaly_score} · CUSUM: ${r.cusum_value}`);
        } else {
          addLog(`[OK] ${r.device} — NORMAL · score ${r.trust_score}/100${isManual ? " [MANUAL INPUT]" : ""}`);
        }
      });

      if (anomalies.length > 0) {
        showToast(`🚨 ${anomalies.length} anomaly detected with your values!`, "🚨");
      } else {
        showToast(`✅ Your values scored as NORMAL by model`, "✅");
      }
    } catch (err) {
      addLog(`[CRITICAL] Manual params error: ${err.message || "Backend unreachable"}`);
      showToast(`Error: ${err.message || "Backend unreachable"}`, "❌");
    }
    setLoading(false);
  };

  // ── Reset System ───────────────────────────────────────────────
  const resetSystem = async () => {
    if (!window.confirm("Reset all scores and alerts?")) return;
    try {
      await fetch(`${API}/api/reset`, { method: "POST" });
      setLastResults({});
      setCycleCount(0);
      setTermLogs(["[OK] System reset complete · All scores restored to 90"]);
      setAttackProgress(0);
      setIsAttacking(false);
      if (attackIntervalRef.current) clearInterval(attackIntervalRef.current);
      await fetchAll();
      if (selDevice) fetchHistory(selDevice);
      showToast("System reset complete", "🔄");
    } catch {
      addLog("[CRITICAL] Backend unreachable during reset");
      showToast("Backend unreachable", "❌");
    }
  };

  // ── Add Device ─────────────────────────────────────────────────
  const addDevice = async (e) => {
    e.preventDefault();
    if (!newDevName.trim() || !newDevLoc.trim()) return;
    setAddDevLoading(true);
    try {
      const resp = await fetch(`${API}/api/devices`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: newDevName.trim(), role: newDevRole, location: newDevLoc.trim() }),
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        const msg = typeof data.detail === "string" ? data.detail :
          (Array.isArray(data.detail) ? data.detail[0]?.msg || data.detail[0] : data.detail) || "Failed to add device";
        throw new Error(msg);
      }
      addLog(`[OK] Device "${newDevName.trim()}" added to Trust Matrix`);
      showToast(`✅ Device "${newDevName.trim()}" added!`, "✅");
      setAddDeviceOpen(false);
      setNewDevName("");
      setNewDevLoc("");
      setNewDevRole("SENSOR");
      await fetchAll();
      await fetchDeviceList();
    } catch (err) {
      showToast(`❌ ${err.message}`, "❌");
    }
    setAddDevLoading(false);
  };

  // ── Delete Device ──────────────────────────────────────────────
  const deleteDevice = async (deviceName, e) => {
    e.stopPropagation();
    if (!window.confirm(`Remove "${deviceName}" from the Trust Matrix? This cannot be undone.`)) return;
    try {
      const resp = await fetch(`${API}/api/devices/${encodeURIComponent(deviceName)}`, { method: "DELETE" });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        const msg = typeof data.detail === "string" ? data.detail :
          (Array.isArray(data.detail) ? data.detail[0]?.msg || data.detail[0] : data.detail) || "Failed to delete";
        throw new Error(msg);
      }
      addLog(`[OK] Device "${deviceName}" removed from Trust Matrix`);
      showToast(`Device "${deviceName}" removed`, "🗑️");
      setSelectedDevice(null);
      await fetchAll();
      await fetchDeviceList();
    } catch (err) {
      showToast(`❌ ${err.message}`, "❌");
    }
  };

  const [threatText, threatClass] = devices.length
    ? getThreatLevel(devices)
    : ["NOMINAL", "threat-nominal"];

  // ── Offline Banner ─────────────────────────────────────────────
  if (!backendOk) return (
    <div className="app-shell">
      <Sidebar
        tab={tab} setTab={setTab}
        cycleCount={0} dbStatus="error"
        devices={[]} alerts={[]} stats={null}
        threatText="OFFLINE" threatClass="threat-critical"
      />
      <div className="app-content">
        <div className="offline-banner">
          <div style={{ fontSize: 52 }}>🔴</div>
          <h2 style={{ fontFamily: "var(--font-data)", fontSize: 20, color: "var(--status-crit)", letterSpacing: 3 }}>
            BACKEND OFFLINE
          </h2>
          <p style={{ color: "var(--text-secondary)", maxWidth: 480, lineHeight: 1.7, fontSize: 13 }}>
            The Python API server is not running. Start it with the commands below, then retry.
          </p>
          <div className="offline-code">
            pip install fastapi uvicorn scikit-learn numpy<br />
            python backend.py
          </div>
          <button className="btn btn-primary" onClick={() => { fetchAll(); fetchDeviceList(); }}>
            ↺ Retry Connection
          </button>
        </div>
      </div>
    </div>
  );

  // ── Main Render ────────────────────────────────────────────────
  return (
    <div className="app-shell">
      {/* ── LEFT SIDEBAR ── */}
      <Sidebar
        tab={tab} setTab={setTab}
        cycleCount={cycleCount} dbStatus={dbStatus}
        devices={devices} alerts={alerts} stats={stats}
        threatText={threatText} threatClass={threatClass}
      />

      {/* ── RIGHT CONTENT AREA ── */}
      <div className="app-content">
        {/* Top bar */}
        <header className="topbar">
          <div className="topbar-left">
            <div className="topbar-title">
              {tab === "dashboard" ? "COMMAND CENTER" :
               tab === "alerts"   ? "ALERT FEED" :
               tab === "analytics"? "ANALYTICS" : "DATABASE"}
            </div>
            <div className="topbar-sub">Adaptive Trust &amp; Drift Intelligence · Indian Army IoT</div>
          </div>
          <div className="topbar-right">
            {/* Attack Target + controls */}
            <select
              className="device-select"
              style={{ minWidth: 200 }}
              value={attackTarget}
              onChange={(e) => setAttackTarget(e.target.value)}
            >
              <option value="none">[ NORMAL CYCLE ]</option>
              {deviceList.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
            <button
              className="btn btn-primary"
              onClick={runCycleWithLogs}
              disabled={loading || isAttacking}
            >
              {loading ? <><div className="loading-spinner" />Processing...</> : <>▶ Run Cycle</>}
            </button>
            <button className="btn btn-green" onClick={fetchAll}>↻</button>
            <button className="btn btn-danger" onClick={resetSystem}>⟳</button>
          </div>
        </header>

        {/* Ticker */}
        <div className="ticker">
          <span className="ticker-inner">
            ◆ &nbsp;ATLAS-TDI DEFENSE NETWORK&nbsp; ◆ &nbsp;
            ISOLATION FOREST ML: ACTIVE&nbsp; ◆ &nbsp;
            CUSUM DRIFT DETECTION: ACTIVE&nbsp; ◆ &nbsp;
            SHAP EXPLAINABILITY: ENABLED&nbsp; ◆ &nbsp;
            CLASSIFICATION: TOP SECRET&nbsp; ◆ &nbsp;
            AUTHORIZED PERSONNEL ONLY&nbsp; ◆ &nbsp;
            CYCLES: {cycleCount}&nbsp; ◆ &nbsp;
            भारतीय सेना · Indian Army&nbsp; ◆ &nbsp;
          </span>
        </div>

        {/* Main scrollable content */}
        <main className="main">
          {/* Tab Content */}
          {tab === "dashboard" && (
            <DashboardTab
              devices={devices} alerts={alerts} stats={stats}
              deviceList={deviceList} deviceFilter={deviceFilter} setDeviceFilter={setDeviceFilter}
              lastResults={lastResults}
              selectedDevice={selectedDevice} setSelectedDevice={openDeviceDrawer}
              drawerHistory={drawerHistory} drawerAlerts={drawerAlerts}
              termLogs={termLogs} isAttacking={isAttacking} attackProgress={attackProgress}
              manualParams={manualParams} setManualParams={setManualParams}
              loading={loading}
              setTab={setTab}
              fetchAll={fetchAll} fetchDeviceList={fetchDeviceList} fetchHistory={fetchHistory}
              addLog={addLog} showToast={showToast}
              runWithParams={runWithParams} deleteDevice={deleteDevice}
              addDeviceOpen={addDeviceOpen} setAddDeviceOpen={setAddDeviceOpen}
              newDevName={newDevName} setNewDevName={setNewDevName}
              newDevRole={newDevRole} setNewDevRole={setNewDevRole}
              newDevLoc={newDevLoc} setNewDevLoc={setNewDevLoc}
              addDevLoading={addDevLoading}
              addDevice={addDevice}
              API={API}
              threatText={threatText} threatClass={threatClass}
            />
          )}

          {tab === "alerts" && <AlertsTab alerts={alerts} />}

          {tab === "analytics" && (
            <AnalyticsTab
              deviceList={deviceList}
              history={history}
              selDevice={selDevice} setSelDevice={setSelDevice}
              fetchHistory={fetchHistory}
              lastResults={lastResults}
              stats={stats}
            />
          )}

          {tab === "database" && <DatabaseTab alerts={alerts} />}

          <Footer />
        </main>
      </div>

      <Toast toast={toast} />
    </div>
  );
}
