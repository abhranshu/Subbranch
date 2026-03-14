# ═══════════════════════════════════════════════════════════════
#  ATLAS-TDI  —  FASTAPI BACKEND
#  Team Code Crafters | Eclipse Hackathon — GDG JSSATEB
#
#  HOW TO RUN:
#    pip install fastapi uvicorn scikit-learn numpy pandas
#    python backend.py
# ═══════════════════════════════════════════════════════════════

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os
from pydantic import BaseModel
from typing import Optional
from urllib.parse import unquote
import sqlite3, json
from datetime import datetime

from ml_engine import (
    train_models,
    run_cycle,
    DEVICE_PROFILES,
    THREAT_SCENARIOS,
    FEATURE_NAMES,
    NORMAL_RANGES,
)

# ── APP ───────────────────────────────────────────────────────────
app = FastAPI(title="ATLAS-TDI Defense API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── DEVICE METADATA ───────────────────────────────────────────────
DEVICE_META = {
    "Border Surveillance Camera":  {"id": "DEV-001", "role": "CAMERA",  "location": "NORTH PERIMETER"},
    "Perimeter Radar Sensor":      {"id": "DEV-002", "role": "RADAR",   "location": "EAST BORDER"},
    "Base Access Control Lock":    {"id": "DEV-003", "role": "LOCK",    "location": "MAIN GATE"},
    "Drone Communication Unit":    {"id": "DEV-004", "role": "DRONE",   "location": "AIRFIELD DELTA"},
    "Environmental Threat Sensor": {"id": "DEV-005", "role": "SENSOR",  "location": "SOUTH ZONE"},
    "Secure Command Hub":          {"id": "DEV-006", "role": "HUB",     "location": "HQ BUILDING"},
}

# ── TRAIN ML MODELS ONCE ─────────────────────────────────────────
print("🔧 Training Isolation Forest models...")
ML_MODELS, ML_SCALERS, ML_DATA_STORE, ML_DATA_INFO = train_models()
print("✅ ML models ready")

# ── IN-MEMORY STATE ──────────────────────────────────────────────
CURRENT_SCORES: dict = {d: 90 for d in DEVICE_PROFILES}
HISTORY_SCORES: dict = {d: []  for d in DEVICE_PROFILES}
CYCLE_COUNT:    int  = 0

# ── DATABASE ─────────────────────────────────────────────────────

def get_db():
    return sqlite3.connect("atlas_defense.db", check_same_thread=False)

def init_db():
    conn = get_db()
    c    = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS devices (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        name         TEXT UNIQUE,
        role         TEXT,
        location     TEXT,
        trust_score  INTEGER DEFAULT 90,
        status       TEXT    DEFAULT 'TRUSTED',
        last_updated TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS alerts (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        device_name   TEXT,
        threat        TEXT,
        drift_type    TEXT,
        detail        TEXT,
        severity      TEXT,
        score         INTEGER,
        anomaly_score REAL,
        cusum_value   REAL,
        shap_json     TEXT,
        timestamp     TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS score_history (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        device_name   TEXT,
        trust_score   INTEGER,
        anomaly_score REAL,
        ml_verdict    TEXT,
        timestamp     TEXT
    )""")

    conn.commit()

    c.execute("SELECT COUNT(*) FROM devices")
    if c.fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for name, meta in DEVICE_META.items():
            c.execute(
                "INSERT INTO devices (name,role,location,trust_score,status,last_updated) VALUES (?,?,?,90,'TRUSTED',?)",
                (name, meta["role"], meta["location"], now)
            )
        conn.commit()
    conn.close()

def db_update_device(name, score, status):
    conn = get_db()
    now  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE devices SET trust_score=?,status=?,last_updated=? WHERE name=?",
                 (score, status, now, name))
    conn.commit()
    conn.close()

def db_add_device(name: str, role: str, location: str):
    """Insert a new device. Raises HTTPException if name already exists."""
    conn = get_db()
    cur  = conn.execute("SELECT 1 FROM devices WHERE name = ?", (name.strip(),))
    if cur.fetchone() is not None:
        conn.close()
        raise HTTPException(status_code=409, detail=f"Device already exists: {name}")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO devices (name, role, location, trust_score, status, last_updated) VALUES (?, ?, ?, 90, 'TRUSTED', ?)",
        (name.strip(), role, location.strip(), now),
    )
    conn.commit()
    conn.close()

def db_save_alert(name, threat, drift, detail, severity, score, a_score, cusum, shap):
    conn = get_db()
    now  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """INSERT INTO alerts
           (device_name,threat,drift_type,detail,severity,score,
            anomaly_score,cusum_value,shap_json,timestamp)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (name, threat, drift, detail, severity, score,
         round(float(a_score), 4), round(float(cusum), 3),
         json.dumps(shap), now)
    )
    conn.commit()
    conn.close()

def db_save_history(name, score, a_score, verdict):
    conn = get_db()
    now  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """INSERT INTO score_history
           (device_name,trust_score,anomaly_score,ml_verdict,timestamp)
           VALUES (?,?,?,?,?)""",
        (name, score, round(float(a_score), 4), verdict, now)
    )
    conn.commit()
    conn.close()

def db_get_devices():
    conn  = get_db()
    rows  = conn.execute("SELECT * FROM devices").fetchall()
    conn.close()
    return rows

def db_get_alerts(limit=20):
    conn  = get_db()
    rows  = conn.execute(
        "SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows

def db_get_history(device_name):
    conn  = get_db()
    rows  = conn.execute("""
        SELECT trust_score, anomaly_score, ml_verdict, timestamp
        FROM score_history WHERE device_name=?
        ORDER BY timestamp ASC LIMIT 40
    """, (device_name,)).fetchall()
    conn.close()
    return rows

def db_delete_device(device_name: str):
    """Remove device from DB and its alerts/history. Also clears in-memory score state."""
    conn = get_db()
    conn.execute("DELETE FROM devices WHERE name = ?", (device_name,))
    conn.execute("DELETE FROM alerts WHERE device_name = ?", (device_name,))
    conn.execute("DELETE FROM score_history WHERE device_name = ?", (device_name,))
    conn.commit()
    conn.close()
    # Keep in-memory state in sync (remove from CURRENT_SCORES / HISTORY_SCORES if present)
    global CURRENT_SCORES, HISTORY_SCORES
    CURRENT_SCORES.pop(device_name, None)
    HISTORY_SCORES.pop(device_name, None)

init_db()

# ── REQUEST MODELS ────────────────────────────────────────────────
class CycleRequest(BaseModel):
    attack_device:  Optional[str]  = None
    manual_params:  Optional[dict] = None

class AddDeviceRequest(BaseModel):
    name:     str
    role:     str = "SENSOR"
    location: str

# ── API ROUTES ────────────────────────────────────────────────────

@app.get("/api/status")
def api_status():
    """API health/status (for checks)."""
    return {
        "system":    "ATLAS-TDI",
        "status":    "OPERATIONAL",
        "ml_engine": "Isolation Forest + CUSUM",
        "devices":   len(DEVICE_PROFILES),
    }

def _dashboard_path():
    """Resolve path to index.html (script dir or cwd)."""
    for base in [os.path.dirname(os.path.abspath(__file__)), os.getcwd()]:
        p = os.path.join(base, "index.html")
        if os.path.isfile(p):
            return p
    return None

@app.get("/")
@app.get("/index.html")
def serve_dashboard():
    """Serve the dashboard UI so one server runs everything."""
    path = _dashboard_path()
    if not path:
        return {"error": "index.html not found", "cwd": os.getcwd(), "system": "ATLAS-TDI"}
    return FileResponse(path, media_type="text/html")

@app.get("/api/devices")
def get_devices():
    devices = []
    for r in db_get_devices():
        meta = DEVICE_META.get(r[1], {})
        devices.append({
            "id":           meta.get("id", f"DEV-{r[0]:03d}"),
            "name":         r[1],
            "role":         r[2],
            "location":     r[3],
            "trust_score":  r[4],
            "status":       r[5],
            "last_updated": r[6],
        })
    return devices

@app.post("/api/devices")
def add_device(req: AddDeviceRequest):
    """Add a new device to the Trust Matrix."""
    if not req.name or not req.name.strip():
        raise HTTPException(status_code=400, detail="Device name is required")
    if not req.location or not req.location.strip():
        raise HTTPException(status_code=400, detail="Location is required")
    db_add_device(req.name, req.role or "SENSOR", req.location)
    return {"status": "created", "device": {"name": req.name.strip(), "role": req.role, "location": req.location.strip()}}

@app.get("/api/devices/list")
def get_device_list():
    conn  = get_db()
    rows  = conn.execute("SELECT name FROM devices").fetchall()
    conn.close()
    return [r[0] for r in rows]

@app.delete("/api/devices/{device_name:path}")
def delete_device(device_name: str):
    """Delete a device from the Trust Matrix (DB + in-memory state)."""
    device_name = unquote(device_name).rstrip("/")
    conn = get_db()
    cur  = conn.execute("SELECT 1 FROM devices WHERE name = ?", (device_name,))
    if cur.fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Device not found: {device_name}")
    conn.close()
    db_delete_device(device_name)
    return {"status": "deleted", "device": device_name}

@app.get("/api/alerts")
def get_alerts(limit: int = 20):
    alerts = []
    for r in db_get_alerts(limit):
        alerts.append({
            "id":           r[0],
            "device_name":  r[1],
            "threat":       r[2],
            "drift_type":   r[3],
            "detail":       r[4],
            "severity":     r[5],
            "score":        r[6],
            "anomaly_score":r[7],
            "cusum_value":  r[8],
            "shap":         json.loads(r[9]) if r[9] else {},
            "timestamp":    r[10],
        })
    return alerts

@app.get("/api/history/{device_name}")
def get_history(device_name: str):
    return [
        {"trust_score": r[0], "anomaly_score": r[1],
         "ml_verdict":  r[2], "timestamp":     r[3]}
        for r in db_get_history(device_name)
    ]

@app.get("/api/stats")
def get_stats():
    conn     = get_db()
    devices  = conn.execute("SELECT trust_score FROM devices").fetchall()
    alerts   = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
    critical = conn.execute("SELECT COUNT(*) FROM alerts WHERE severity='CRITICAL'").fetchone()[0]
    conn.close()
    scores  = [d[0] for d in devices]
    avg     = round(sum(scores) / len(scores), 1) if scores else 0
    return {
        "total_devices":   len(scores),
        "trusted_devices": sum(1 for s in scores if s >= 80),
        "at_risk_devices": sum(1 for s in scores if s < 40),
        "avg_trust_score": avg,
        "total_alerts":    alerts,
        "critical_alerts": critical,
        "cycles_run":      CYCLE_COUNT,
        "ml_model":        "Isolation Forest",
        "drift_detection": "CUSUM",
        "explainability":  "SHAP-style",
        "n_estimators":    200,
        "contamination":   "auto",
        "features":        10,
        "dataset":         "CICIoT2023",
    }

@app.get("/api/normal_ranges")
def get_normal_ranges():
    return NORMAL_RANGES

@app.post("/api/cycle")
def run_monitoring_cycle(req: CycleRequest):
    """
    Run one ML monitoring cycle.

    Option A — Normal:  { "attack_device": null, "manual_params": null }
    Option B — Attack:  { "attack_device": "Border Surveillance Camera" }
    Option C — Manual:  { "manual_params": { "Border Surveillance Camera":
                            { "packet_rate": 9000, "syn_count": 800 } } }
    """
    global CURRENT_SCORES, HISTORY_SCORES, CYCLE_COUNT

    CYCLE_COUNT += 1

    try:
        results = run_cycle(
            ML_MODELS,
            ML_SCALERS,
            ML_DATA_STORE,
            CURRENT_SCORES,
            HISTORY_SCORES,
            req.attack_device,
            req.manual_params or {},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ML engine error: {str(e)}")

    for r in results:
        device = r["device"]

        # Update in-memory scores
        CURRENT_SCORES[device] = r["trust_score"]
        HISTORY_SCORES.setdefault(device, []).append(r["trust_score"])

        # Persist to database
        db_update_device(device, r["trust_score"], r["band"])
        db_save_history(device, r["trust_score"], r["anomaly_score"], r["ml_verdict"])

        # Save alert if anomaly or drift detected
        if r.get("is_anomaly") or r.get("cusum_drift"):
            db_save_alert(
                device,
                r.get("alert_threat",   "ANOMALY DETECTED"),
                r.get("alert_drift",    "SUDDEN COMPROMISE"),
                r.get("alert_detail",   "Isolation Forest detected anomaly."),
                r.get("alert_severity", "HIGH"),
                r["trust_score"],
                r["anomaly_score"],
                r["cusum_value"],
                r["shap"],
            )

    return {"cycle": CYCLE_COUNT, "results": results}

@app.post("/api/reset")
def reset_system():
    global CURRENT_SCORES, HISTORY_SCORES, CYCLE_COUNT
    conn = get_db()
    now  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE devices SET trust_score=90,status='TRUSTED',last_updated=?", (now,))
    conn.execute("DELETE FROM alerts")
    conn.execute("DELETE FROM score_history")
    conn.commit()
    conn.close()
    CURRENT_SCORES = {d: 90 for d in DEVICE_PROFILES}
    HISTORY_SCORES = {d: []  for d in DEVICE_PROFILES}
    CYCLE_COUNT    = 0
    return {"status": "reset complete"}

# ── RUN ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    print("🛡️  ATLAS-TDI Defense API starting...")
    print("📡  API: http://localhost:8000")
    print("📖  Docs: http://localhost:8000/docs")
    uvicorn.run("backend:app", host="0.0.0.0", port=8000, reload=False)