# ═══════════════════════════════════════════════════════════════
#  ATLAS-TDI  —  FASTAPI BACKEND  (Supabase REST API)
#  Team Code Crafters | Eclipse Hackathon — GDG JSSATEB
#
#  HOW TO RUN:
#    pip install fastapi uvicorn scikit-learn numpy pandas supabase python-dotenv
#    python backend.py
# ═══════════════════════════════════════════════════════════════

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os, json
from pydantic import BaseModel
from typing import Optional
from urllib.parse import unquote
from datetime import datetime, timezone
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

from ml_engine import (
    train_models,
    run_cycle,
    DEVICE_PROFILES,
    THREAT_SCENARIOS,
    FEATURE_NAMES,
    NORMAL_RANGES,
)

# ── APP ───────────────────────────────────────────────────────────
app = FastAPI(title="ATLAS-TDI Defense API", version="2.0.0")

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

# ── SUPABASE CLIENT ───────────────────────────────────────────────
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY") or os.getenv("SUPABASE_ANON_KEY", "")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_KEY (or SUPABASE_ANON_KEY) must be set in .env")

sb: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ── TRAIN ML MODELS ONCE ─────────────────────────────────────────
print("[INFO] Training Isolation Forest models...")
ML_MODELS, ML_SCALERS, ML_DATA_STORE, ML_DATA_INFO = train_models()
print("[INFO] ML models ready")

# ── IN-MEMORY STATE ──────────────────────────────────────────────
CURRENT_SCORES: dict = {d: 90 for d in DEVICE_PROFILES}
HISTORY_SCORES: dict = {d: []  for d in DEVICE_PROFILES}
CYCLE_COUNT:    int  = 0

# ── HELPERS ───────────────────────────────────────────────────────
def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

# ── DATABASE FUNCTIONS (via Supabase REST) ────────────────────────

def db_ensure_devices():
    """Upsert all 6 default devices so they always exist."""
    for name, meta in DEVICE_META.items():
        sb.table("devices").upsert({
            "id":          meta["id"],
            "name":        name,
            "type":        meta["role"],
            "role":        meta["role"],
            "location":    meta["location"],
            "trust_score": 90,
            "status":      "TRUSTED",
            "last_updated": now_iso(),
        }, on_conflict="name").execute()

def db_update_device(name: str, score: int, status: str):
    sb.table("devices").update({
        "trust_score": score,
        "status":      status,
        "last_updated": now_iso(),
    }).eq("name", name).execute()

def db_add_device(name: str, role: str, location: str):
    res = sb.table("devices").select("id").eq("name", name.strip()).execute()
    if res.data:
        raise HTTPException(status_code=409, detail=f"Device already exists: {name}")
    count_res = sb.table("devices").select("id", count="exact").execute()
    count = count_res.count or 0
    dev_id = f"DEV-{(count + 1):03d}"
    sb.table("devices").insert({
        "id":          dev_id,
        "name":        name.strip(),
        "type":        role,
        "role":        role,
        "location":    location.strip(),
        "trust_score": 90,
        "status":      "TRUSTED",
        "last_updated": now_iso(),
    }).execute()

def db_save_alert(name, threat, drift, detail, severity, score, a_score, cusum, shap):
    sb.table("alerts").insert({
        "device_name":  name,
        "threat":       threat,
        "drift_type":   drift,
        "detail":       detail,
        "severity":     severity,
        "score":        score,
        "anomaly_score": round(float(a_score), 4),
        "cusum_value":  round(float(cusum), 3),
        "shap_json":    shap,
        "timestamp":    now_iso(),
    }).execute()

def db_save_history(name: str, score: int, a_score: float, verdict: str):
    sb.table("score_history").insert({
        "device_name":  name,
        "trust_score":  score,
        "anomaly_score": round(float(a_score), 4),
        "ml_verdict":   verdict,
        "timestamp":    now_iso(),
    }).execute()

def db_get_devices():
    res = sb.table("devices")\
            .select("id, name, role, location, trust_score, status, last_updated")\
            .order("id")\
            .execute()
    return res.data or []

def db_get_alerts(limit: int = 20):
    res = sb.table("alerts")\
            .select("id, device_name, threat, drift_type, detail, severity, score, anomaly_score, cusum_value, shap_json, timestamp")\
            .order("timestamp", desc=True)\
            .limit(limit)\
            .execute()
    return res.data or []

def db_get_history(device_name: str):
    res = sb.table("score_history")\
            .select("trust_score, anomaly_score, ml_verdict, timestamp")\
            .eq("device_name", device_name)\
            .order("timestamp")\
            .limit(40)\
            .execute()
    return res.data or []

def db_delete_device(device_name: str):
    sb.table("score_history").delete().eq("device_name", device_name).execute()
    sb.table("alerts").delete().eq("device_name", device_name).execute()
    sb.table("devices").delete().eq("name", device_name).execute()
    global CURRENT_SCORES, HISTORY_SCORES
    CURRENT_SCORES.pop(device_name, None)
    HISTORY_SCORES.pop(device_name, None)

def db_reset_all():
    sb.table("alerts").delete().neq("id", 0).execute()
    sb.table("score_history").delete().neq("id", 0).execute()
    sb.table("devices").update({
        "trust_score": 90,
        "status": "TRUSTED",
        "last_updated": now_iso(),
    }).neq("id", "").execute()

# Ensure devices exist on startup
print("[INFO] Connecting to Supabase...")
db_ensure_devices()
print("[INFO] Supabase database ready")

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
    return {
        "system":    "ATLAS-TDI",
        "status":    "OPERATIONAL",
        "ml_engine": "Isolation Forest + CUSUM",
        "db":        "Supabase / PostgreSQL",
        "devices":   len(DEVICE_PROFILES),
    }

def _dashboard_path():
    for base in [os.path.dirname(os.path.abspath(__file__)), os.getcwd()]:
        p = os.path.join(base, "index.html")
        if os.path.isfile(p):
            return p
    return None

@app.get("/")
@app.get("/index.html")
def serve_dashboard():
    path = _dashboard_path()
    if not path:
        return {"system": "ATLAS-TDI", "db": "Supabase"}
    return FileResponse(path, media_type="text/html")

@app.get("/api/devices")
def get_devices():
    rows = db_get_devices()
    return [
        {
            "id":           r.get("id", ""),
            "name":         r.get("name", ""),
            "role":         r.get("role") or "SENSOR",
            "location":     r.get("location") or "UNKNOWN",
            "trust_score":  r.get("trust_score", 90),
            "status":       r.get("status", "TRUSTED"),
            "last_updated": r.get("last_updated", ""),
        }
        for r in rows
    ]

@app.post("/api/devices")
def add_device(req: AddDeviceRequest):
    if not req.name or not req.name.strip():
        raise HTTPException(status_code=400, detail="Device name is required")
    if not req.location or not req.location.strip():
        raise HTTPException(status_code=400, detail="Location is required")
    db_add_device(req.name, req.role or "SENSOR", req.location)
    return {"status": "created", "device": {
        "name": req.name.strip(), "role": req.role, "location": req.location.strip()
    }}

@app.get("/api/devices/list")
def get_device_list():
    res = sb.table("devices").select("name").order("id").execute()
    return [r["name"] for r in (res.data or [])]

@app.delete("/api/devices/{device_name:path}")
def delete_device(device_name: str):
    device_name = unquote(device_name).rstrip("/")
    res = sb.table("devices").select("name").eq("name", device_name).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail=f"Device not found: {device_name}")
    db_delete_device(device_name)
    return {"status": "deleted", "device": device_name}

@app.get("/api/alerts")
def get_alerts(limit: int = 20):
    rows = db_get_alerts(limit)
    result = []
    for r in rows:
        shap_val = r.get("shap_json") or {}
        if isinstance(shap_val, str):
            try:
                shap_val = json.loads(shap_val)
            except Exception:
                shap_val = {}
        result.append({
            "id":           r.get("id"),
            "device_name":  r.get("device_name"),
            "threat":       r.get("threat"),
            "drift_type":   r.get("drift_type"),
            "detail":       r.get("detail"),
            "severity":     r.get("severity"),
            "score":        r.get("score"),
            "anomaly_score":r.get("anomaly_score"),
            "cusum_value":  r.get("cusum_value"),
            "shap":         shap_val,
            "timestamp":    r.get("timestamp"),
        })
    return result

@app.get("/api/history/{device_name}")
def get_history(device_name: str):
    return [
        {
            "trust_score":  r.get("trust_score"),
            "anomaly_score":r.get("anomaly_score"),
            "ml_verdict":   r.get("ml_verdict"),
            "timestamp":    r.get("timestamp"),
        }
        for r in db_get_history(device_name)
    ]

@app.get("/api/stats")
def get_stats():
    dev_res = sb.table("devices").select("trust_score").execute()
    scores  = [r["trust_score"] for r in (dev_res.data or [])]
    al_res  = sb.table("alerts").select("id", count="exact").execute()
    cr_res  = sb.table("alerts").select("id", count="exact").eq("severity", "CRITICAL").execute()
    avg = round(sum(scores) / len(scores), 1) if scores else 0
    return {
        "total_devices":   len(scores),
        "trusted_devices": sum(1 for s in scores if s >= 80),
        "at_risk_devices": sum(1 for s in scores if s < 40),
        "avg_trust_score": avg,
        "total_alerts":    al_res.count or 0,
        "critical_alerts": cr_res.count or 0,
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
    global CURRENT_SCORES, HISTORY_SCORES, CYCLE_COUNT

    CYCLE_COUNT += 1

    try:
        results = run_cycle(
            ML_MODELS, ML_SCALERS, ML_DATA_STORE,
            CURRENT_SCORES, HISTORY_SCORES,
            req.attack_device,
            req.manual_params or {},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ML engine error: {str(e)}")

    for r in results:
        device = r["device"]
        CURRENT_SCORES[device] = r["trust_score"]
        HISTORY_SCORES.setdefault(device, []).append(r["trust_score"])

        db_update_device(device, r["trust_score"], r["band"])
        db_save_history(device, r["trust_score"], r["anomaly_score"], r["ml_verdict"])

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
    db_reset_all()
    CURRENT_SCORES = {d: 90 for d in DEVICE_PROFILES}
    HISTORY_SCORES = {d: []  for d in DEVICE_PROFILES}
    CYCLE_COUNT    = 0
    return {"status": "reset complete"}

# ── RUN ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    print("[INFO] ATLAS-TDI Defense API starting on http://localhost:8000")
    uvicorn.run("backend:app", host="0.0.0.0", port=8000, reload=False)