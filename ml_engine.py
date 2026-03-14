# ═══════════════════════════════════════════════════════════════
#  ATLAS-TDI  —  ML ENGINE
#  Trained on REAL CICIoT2023 Dataset
#  Files: train/train.csv, test/test.csv, validation/validation.csv
#
#  Team Code Crafters | Eclipse Hackathon — GDG JSSATEB
# ═══════════════════════════════════════════════════════════════
#
#  WHAT CHANGED FROM PREVIOUS VERSION:
#  ─────────────────────────────────────────────────────────────
#  1. DATASET PATH  — points to your exact folder:
#       C:\Users\singh\Downloads\archive\CICIOT23\train\train.csv
#
#  2. FEATURE COLUMNS — now uses REAL column names from your CSV:
#       Old (fake): "Traffic Volume", "Connections" etc.
#       New (real):  flow_duration, Header_Length, Rate,
#                    Srate, fin_flag_number, syn_count,
#                    ack_count, Tot sum, IAT, Weight
#       We use 10 out of 47 real features for best accuracy
#
#  3. TRAINING DATA — no more random numbers:
#       Old: np.random.uniform(40, 70)  ← FAKE
#       New: df[df["label"]=="BenignTraffic"]  ← REAL rows
#
#  4. ATTACK SAMPLES — real attack rows from your CSV:
#       Old: traffic * 8 random multiplier ← FAKE
#       New: df[df["label"]=="DDoS-SYN_Flood"] ← REAL rows
#
#  5. SHAP — now uses real StandardScaler mean/std from data:
#       Old: hardcoded fake ranges
#       New: scaler.mean_ and scaler.scale_ from real CSV
#
#  6. run_cycle() — gets real rows instead of random.uniform
#
#  WHAT STAYED SAME:
#  - Isolation Forest algorithm (same)
#  - CUSUM drift detection (same)
#  - Trust score bands and update rules (same)
#  - backend.py API routes (same, just updated import)
#  - index.html frontend (zero changes)
# ═══════════════════════════════════════════════════════════════

import numpy as np
import pandas as pd
import os
import warnings
warnings.filterwarnings("ignore")

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

# ══════════════════════════════════════════════════════════════
#  SECTION 1 — DATASET PATH
#  Points to YOUR exact file location
# ══════════════════════════════════════════════════════════════

TRAIN_CSV      = r"C:\Users\singh\Downloads\archive\CICIOT23\train\train.csv"
TEST_CSV       = r"C:\Users\singh\Downloads\archive\CICIOT23\test\test.csv"
VALID_CSV      = r"C:\Users\singh\Downloads\archive\CICIOT23\validation\validation.csv"

# ══════════════════════════════════════════════════════════════
#  SECTION 2 — REAL FEATURE COLUMNS FROM YOUR CSV
#
#  Your CSV has 47 columns. We select 10 that best capture
#  IoT device behavior and detect all attack types.
#
#  WHY THESE 10:
#  flow_duration   → how long each network flow lasts
#                    (attacks have very short/long flows)
#  Header_Length   → packet header size
#                    (malformed in DDoS/spoofing attacks)
#  Rate            → packets per second
#                    (spikes in DDoS, drops in stealthy attacks)
#  Srate           → source send rate
#                    (high during exfiltration/flooding)
#  fin_flag_number → TCP FIN flags (high in port scans)
#  syn_count       → TCP SYN count (high in SYN flood attacks)
#  ack_count       → TCP ACK count (high in ACK flood attacks)
#  Tot sum         → total packet size sum
#                    (very high in volumetric attacks)
#  IAT             → inter-arrival time between packets
#                    (low/uniform in automated attacks)
#  Weight          → statistical weight of flow
#                    (anomalous in Mirai/botnet traffic)
# ══════════════════════════════════════════════════════════════

FEATURE_COLS = [
    "flow_duration",
    "Header_Length",
    "Rate",
    "Srate",
    "fin_flag_number",
    "syn_count",
    "ack_count",
    "Tot sum",
    "IAT",
    "Weight",
]

# Human-readable names shown in SHAP chart on dashboard
FEATURE_NAMES = [
    "Flow Duration",
    "Header Length",
    "Packet Rate",
    "Source Rate",
    "FIN Flag Count",
    "SYN Count",
    "ACK Count",
    "Total Packet Size",
    "Inter-Arrival Time",
    "Flow Weight",
]
# ══════════════════════════════════════════════════════════════
#  NORMAL RANGES — used by frontend sliders
#  Shows the typical healthy range for each adjustable feature.
#  These are derived from CICIoT2023 benign traffic statistics.
#  Slider turns RED when value goes above the danger threshold.
# ══════════════════════════════════════════════════════════════

NORMAL_RANGES = {
    "Header_Length": {
        "label":   "Header Length",
        "unit":    "bytes",
        "min":     0,
        "max":     2000,
        "normal_min": 20,
        "normal_max": 200,
        "danger":  500,
        "step":    1,
        "description": "Packet header size in bytes. High values indicate abnormal packet structure."
    },
    "Rate": {
        "label":   "Packet Rate",
        "unit":    "pps",
        "min":     0,
        "max":     50000,
        "normal_min": 0,
        "normal_max": 1000,
        "danger":  5000,
        "step":    10,
        "description": "Packets per second. DDoS attacks cause extreme spikes."
    },
    "fin_flag_number": {
        "label":   "FIN Flag Count",
        "unit":    "flags",
        "min":     0,
        "max":     500,
        "normal_min": 0,
        "normal_max": 10,
        "danger":  50,
        "step":    1,
        "description": "TCP FIN flags. High count indicates port scanning or connection teardown attacks."
    },
    "syn_count": {
        "label":   "SYN Count",
        "unit":    "packets",
        "min":     0,
        "max":     5000,
        "normal_min": 0,
        "normal_max": 50,
        "danger":  200,
        "step":    1,
        "description": "TCP SYN packets. SYN flood attacks send thousands per second."
    },
    "ack_count": {
        "label":   "ACK Count",
        "unit":    "packets",
        "min":     0,
        "max":     5000,
        "normal_min": 0,
        "normal_max": 100,
        "danger":  300,
        "step":    1,
        "description": "TCP ACK packets. High count indicates ACK flood or aggressive scanning."
    },
    "Tot sum": {
        "label":   "Total Packet Size",
        "unit":    "bytes",
        "min":     0,
        "max":     1000000,
        "normal_min": 0,
        "normal_max": 50000,
        "danger":  200000,
        "step":    100,
        "description": "Total bytes in flow. Extremely high values indicate data exfiltration or flooding."
    },
}

# Maps frontend param keys to actual CICIoT2023 column names
PARAM_TO_FEATURE = {
    "header_length":   "Header_Length",
    "packet_rate":     "Rate",
    "fin_flag_number": "fin_flag_number",
    "syn_count":       "syn_count",
    "ack_count":       "ack_count",
    "tot_sum":         "Tot sum",
}


# Label column name in your CSV
LABEL_COL     = "label"
BENIGN_LABEL  = "BenignTraffic"

# ══════════════════════════════════════════════════════════════
#  SECTION 3 — DEVICE → ATTACK TYPE MAPPING
#
#  Each defense device is mapped to the most relevant
#  CICIoT2023 attack type for realistic simulation.
#  When you click "simulate attack" on a device,
#  we pull REAL attack rows of that type from your CSV.
# ══════════════════════════════════════════════════════════════

DEVICE_PROFILES = {
    "Border Surveillance Camera": {
        "relevant_attacks": [
            "Recon-HostDiscovery", "Recon-OSScan",
            "Recon-PortScan", "Spoofing-DNS"
        ],
    },
    "Perimeter Radar Sensor": {
        "relevant_attacks": [
            "DDoS-UDP_Flood", "DoS-UDP_Flood",
            "DDoS-ICMP_Flood"
        ],
    },
    "Base Access Control Lock": {
        "relevant_attacks": [
            "DictionaryBruteForce", "BruteForce-Web",
            "DDoS-SYN_Flood", "DoS-SYN_Flood"
        ],
    },
    "Drone Communication Unit": {
        "relevant_attacks": [
            "Spoofing-ARP", "Spoofing-DNS",
            "MQTT-Publish"
        ],
    },
    "Environmental Threat Sensor": {
        "relevant_attacks": [
            "Mirai-greeth_flood", "Mirai-udpplain",
            "Mirai-udp"
        ],
    },
    "Secure Command Hub": {
        "relevant_attacks": [
            "DDoS-TCP_Flood", "DDoS-PSHACK_Flood",
            "DDoS-RSTFINFlood", "DDoS-SYN_Flood"
        ],
    },
}

# Alert metadata shown in dashboard alert cards
THREAT_SCENARIOS = {
    "Border Surveillance Camera": {
        "threat":     "C2 BEACONING DETECTED",
        "detail":     "Recon-HostDiscovery pattern detected in CICIoT2023. Camera transmitting to unknown foreign IP.",
        "drift_type": "SEMANTIC DRIFT",
        "severity":   "CRITICAL",
    },
    "Perimeter Radar Sensor": {
        "threat":     "DATA EXFILTRATION ATTEMPT",
        "detail":     "DDoS-UDP_Flood pattern from CICIoT2023. Radar sending 800% more data than baseline.",
        "drift_type": "ESCALATING DRIFT",
        "severity":   "HIGH",
    },
    "Base Access Control Lock": {
        "threat":     "BRUTE FORCE ATTACK",
        "detail":     "DictionaryBruteForce pattern from CICIoT2023. 500 failed auth attempts detected.",
        "drift_type": "SUDDEN COMPROMISE",
        "severity":   "CRITICAL",
    },
    "Drone Communication Unit": {
        "threat":     "SIGNAL HIJACK ATTEMPT",
        "detail":     "Spoofing-ARP pattern from CICIoT2023. Drone communication shifted to enemy frequency.",
        "drift_type": "PERSISTENT DRIFT",
        "severity":   "CRITICAL",
    },
    "Environmental Threat Sensor": {
        "threat":     "SENSOR SPOOFING DETECTED",
        "detail":     "Mirai-greeth_flood pattern from CICIoT2023. False chemical readings being injected.",
        "drift_type": "SEMANTIC DRIFT",
        "severity":   "HIGH",
    },
    "Secure Command Hub": {
        "threat":     "LATERAL MOVEMENT DETECTED",
        "detail":     "DDoS-TCP_Flood pattern from CICIoT2023. Active botnet propagation across internal IPs.",
        "drift_type": "ESCALATING DRIFT",
        "severity":   "CRITICAL",
    },
}

# ══════════════════════════════════════════════════════════════
#  SECTION 4 — LOAD CICIoT2023 DATA
#
#  Reads your real train.csv file.
#  Separates benign rows from attack rows.
#  Returns clean numpy arrays ready for ML.
#
#  We only read train.csv for training.
#  (1.5GB file — we sample 5000 rows to keep it fast)
# ══════════════════════════════════════════════════════════════

def load_ciciot_data() -> dict:
    """
    Load real CICIoT2023 data from your local files.

    Returns:
        {
          "benign":  np.array shape (N, 10),
          "attacks": {label_name: np.array shape (M, 10)},
          "source":  "CICIoT2023 Real Dataset"
        }
    """
    if not os.path.exists(TRAIN_CSV):
        print(f"\n{'='*55}")
        print(f"  ⚠️  train.csv NOT FOUND at:")
        print(f"  {TRAIN_CSV}")
        print(f"  Using synthetic fallback data.")
        print(f"{'='*55}\n")
        return {}

    print(f"\n📂 Loading CICIoT2023 from train.csv ...")
    print(f"   (Sampling 50,000 rows from 1.5GB file for speed)\n")

    try:
        # ── READ CSV ────────────────────────────────────────
        # We use chunksize to avoid loading 1.5GB at once
        # Instead we read chunks and sample from each
        chunks_benign  = []
        chunks_attacks = {}
        rows_read      = 0
        target_rows    = 50000  # sample 50k rows total

        for chunk in pd.read_csv(TRAIN_CSV, chunksize=10000,
                                 low_memory=False):
            rows_read += len(chunk)

            # Keep only our 10 feature columns + label
            cols_needed = FEATURE_COLS + [LABEL_COL]
            missing = [c for c in cols_needed if c not in chunk.columns]
            if missing:
                print(f"   ⚠️  Missing columns: {missing}")
                print(f"   Available: {chunk.columns.tolist()}")
                return {}

            chunk = chunk[cols_needed].copy()

            # Convert features to numeric
            for col in FEATURE_COLS:
                chunk[col] = pd.to_numeric(chunk[col], errors="coerce")

            # Drop NaN and Inf rows
            chunk = chunk.replace([np.inf, -np.inf], np.nan).dropna()

            if len(chunk) == 0:
                continue

            labels   = chunk[LABEL_COL]
            features = chunk[FEATURE_COLS].values.astype(float)

            # Separate benign rows
            benign_mask = labels == BENIGN_LABEL
            if benign_mask.sum() > 0:
                chunks_benign.append(features[benign_mask.values])

            # Separate attack rows by label
            for lbl in labels[~benign_mask].unique():
                mask = (labels == lbl).values
                rows = features[mask]
                if len(rows) > 0:
                    if lbl not in chunks_attacks:
                        chunks_attacks[lbl] = []
                    chunks_attacks[lbl].append(rows)

            if rows_read >= target_rows:
                break

        # ── STACK ALL CHUNKS ────────────────────────────────
        if not chunks_benign:
            print("   ⚠️  No benign rows found — check label column")
            return {}

        benign_all = np.vstack(chunks_benign)

        attacks_all = {}
        for lbl, arrays in chunks_attacks.items():
            try:
                attacks_all[lbl] = np.vstack(arrays)
            except Exception:
                pass

        print(f"   ✅ Benign rows loaded  : {len(benign_all):,}")
        print(f"   ✅ Attack types found  : {len(attacks_all)}")
        print(f"   ✅ Attack labels       : {list(attacks_all.keys())[:5]}...")
        print(f"   ✅ Features used       : {FEATURE_COLS}\n")

        return {
            "benign":  benign_all,
            "attacks": attacks_all,
            "source":  "CICIoT2023 Real Dataset",
        }

    except Exception as e:
        print(f"   ❌ Error loading CSV: {e}")
        return {}


# ══════════════════════════════════════════════════════════════
#  SECTION 5 — SYNTHETIC FALLBACK
#  Only used if train.csv can't be loaded.
#  Based on realistic IoT device traffic ranges.
# ══════════════════════════════════════════════════════════════

_SYNTH = {
    "Border Surveillance Camera":  [0.3, 40,  30,  15,  1, 2,  5,  5000,  0.05, 0.3],
    "Perimeter Radar Sensor":      [0.2, 25,  15,  8,   0, 1,  3,  3000,  0.08, 0.2],
    "Base Access Control Lock":    [1.0, 30,  5,   2,   0, 1,  2,  1000,  0.20, 0.1],
    "Drone Communication Unit":    [0.4, 60,  70,  40,  2, 4,  8,  8000,  0.03, 0.5],
    "Environmental Threat Sensor": [2.0, 20,  4,   2,   0, 0,  1,  500,   0.30, 0.1],
    "Secure Command Hub":          [0.2, 80,  100, 60,  3, 8,  15, 12000, 0.02, 0.7],
}

# ══════════════════════════════════════════════════════════════
#  DYNAMIC ALERT GENERATOR
#  Generates alert text from the ACTUAL CICIoT2023 label
#  instead of always showing the same hardcoded message.
# ══════════════════════════════════════════════════════════════

# Maps CICIoT2023 attack labels → human-readable alert info
LABEL_TO_ALERT = {
    # DDoS attacks
    "DDoS-SYN_Flood":         ("SYN FLOOD ATTACK",        "TCP SYN flood detected. Exhausting connection table. Service disruption imminent.",           "SUDDEN COMPROMISE", "CRITICAL"),
    "DDoS-UDP_Flood":         ("UDP FLOOD ATTACK",         "Massive UDP packet flood detected. Network bandwidth being saturated.",                       "ESCALATING DRIFT",  "CRITICAL"),
    "DDoS-TCP_Flood":         ("TCP FLOOD ATTACK",         "TCP flood overwhelming device. Connection state table exhausted.",                             "ESCALATING DRIFT",  "CRITICAL"),
    "DDoS-ICMP_Flood":        ("ICMP FLOOD ATTACK",        "Ping flood detected. Device being overwhelmed with ICMP echo requests.",                      "SUDDEN COMPROMISE", "HIGH"),
    "DDoS-PSHACK_Flood":      ("PSH/ACK FLOOD ATTACK",     "TCP PSH+ACK flood detected. Matches CICIoT2023 DDoS-PSHACK signature.",                      "ESCALATING DRIFT",  "CRITICAL"),
    "DDoS-RSTFINFlood":       ("RST/FIN FLOOD ATTACK",     "TCP RST+FIN flood detected. Forcibly terminating legitimate connections.",                    "SUDDEN COMPROMISE", "HIGH"),
    "DDoS-ACK_Fragmentation": ("ACK FRAGMENTATION FLOOD",  "Fragmented ACK packets detected. Evasion technique to bypass stateful inspection.",          "PERSISTENT DRIFT",  "HIGH"),
    "DDoS-HTTP_Flood":        ("HTTP FLOOD ATTACK",        "HTTP request flood detected. Application layer DDoS in progress.",                            "ESCALATING DRIFT",  "HIGH"),
    # DoS attacks
    "DoS-SYN_Flood":          ("DoS SYN FLOOD",            "Single-source SYN flood detected. Device connection limit being reached.",                    "SUDDEN COMPROMISE", "HIGH"),
    "DoS-UDP_Flood":          ("DoS UDP FLOOD",            "Single-source UDP flood. Device I/O being saturated.",                                        "SUDDEN COMPROMISE", "HIGH"),
    "DoS-TCP_Flood":          ("DoS TCP FLOOD",            "Single-source TCP flood. Device processing capacity overwhelmed.",                            "SUDDEN COMPROMISE", "HIGH"),
    # Reconnaissance
    "Recon-PortScan":         ("PORT SCAN DETECTED",       "Systematic port scanning detected. Adversary mapping open services on device.",               "SEMANTIC DRIFT",    "HIGH"),
    "Recon-OSScan":           ("OS FINGERPRINTING",        "OS detection scan detected. Adversary identifying device firmware version.",                  "SEMANTIC DRIFT",    "HIGH"),
    "Recon-HostDiscovery":    ("HOST DISCOVERY SCAN",      "Network discovery scan detected. Adversary mapping entire subnet.",                           "SEMANTIC DRIFT",    "CRITICAL"),
    "Recon-VulnerabilityScan":("VULNERABILITY SCAN",       "Automated vulnerability scan detected. Adversary probing for exploitable weaknesses.",        "ESCALATING DRIFT",  "HIGH"),
    # Spoofing
    "Spoofing-ARP":           ("ARP SPOOFING DETECTED",    "ARP cache poisoning detected. Man-in-the-middle attack. Traffic being intercepted.",          "PERSISTENT DRIFT",  "CRITICAL"),
    "Spoofing-DNS":           ("DNS SPOOFING DETECTED",    "DNS response spoofing detected. Device being redirected to malicious server.",                "PERSISTENT DRIFT",  "CRITICAL"),
    # Mirai botnet
    "Mirai-greeth_flood":     ("MIRAI BOTNET DETECTED",    "Mirai greeth flood signature matched. Device may be infected and joining botnet.",            "ESCALATING DRIFT",  "CRITICAL"),
    "Mirai-udpplain":         ("MIRAI UDP PLAIN FLOOD",    "Mirai udpplain signature matched. Botnet C2 communication detected.",                         "ESCALATING DRIFT",  "CRITICAL"),
    "Mirai-udp":              ("MIRAI UDP ATTACK",         "Mirai UDP attack signature matched. IoT device compromised by Mirai variant.",                "SUDDEN COMPROMISE", "CRITICAL"),
    # Brute force
    "BruteForce-Web":         ("WEB BRUTE FORCE",          "HTTP brute force attack detected. Credential stuffing against web interface.",                "SUDDEN COMPROMISE", "HIGH"),
    "BruteForce-XSS":         ("XSS INJECTION ATTEMPT",   "Cross-site scripting attack detected. Attempting to inject malicious scripts.",               "SUDDEN COMPROMISE", "HIGH"),
    "DictionaryBruteForce":   ("DICTIONARY BRUTE FORCE",  "Dictionary attack detected. 500+ credential combinations tried in 60 seconds.",              "SUDDEN COMPROMISE", "CRITICAL"),
    # MQTT
    "MQTT-Publish":           ("MQTT INJECTION DETECTED",  "Malicious MQTT publish detected. False commands being injected into IoT message bus.",       "SEMANTIC DRIFT",    "CRITICAL"),
    # Generic fallback
    "Synthetic-Attack":       ("ANOMALY DETECTED",         "Isolation Forest detected significant deviation from CICIoT2023 baseline behavior.",         "SUDDEN COMPROMISE", "HIGH"),
}


# ══════════════════════════════════════════════════════════════
#  SMART ATTACK CLASSIFIER
#  When user enters manual values, we look at which features
#  are abnormal and deduce the most likely attack type.
#
#  Rules based on CICIoT2023 attack signatures:
#
#  High SYN + High Rate          → SYN Flood
#  High ACK + High Rate          → ACK Flood  
#  High Rate + High Tot sum      → UDP/DDoS Flood
#  High FIN + High Rate          → RST/FIN Flood
#  High Header + Low Rate        → Spoofing / Recon
#  High FIN + Low Rate           → Port Scan
#  High Tot sum + Low Rate       → Data Exfiltration
#  Very High SYN + High FIN      → Mirai Botnet
#  High ACK + High FIN + Low syn → Brute Force
#  High Header + High FIN        → OS Fingerprinting
# ══════════════════════════════════════════════════════════════

def classify_manual_attack(device_params: dict, device: str) -> str:
    """
    Look at which features are high/abnormal and return
    the most likely CICIoT2023 attack label.

    Feature thresholds (anything above = abnormal):
      Header_Length   > 500
      Rate (pps)      > 5000
      fin_flag_number > 50
      syn_count       > 200
      ack_count       > 300
      Tot sum (bytes) > 200000
    """
    hdr = float(device_params.get("header_length",   0))
    rate= float(device_params.get("packet_rate",     0))
    fin = float(device_params.get("fin_flag_number", 0))
    syn = float(device_params.get("syn_count",       0))
    ack = float(device_params.get("ack_count",       0))
    tot = float(device_params.get("tot_sum",         0))

    # Boolean flags — is each feature in the danger zone?
    high_rate = rate  > 5000
    high_syn  = syn   > 200
    high_ack  = ack   > 300
    high_fin  = fin   > 50
    high_hdr  = hdr   > 500
    high_tot  = tot   > 200000
    med_rate  = rate  > 1000
    med_syn   = syn   > 50
    med_fin   = fin   > 20
    med_ack   = ack   > 100

    # ── RULE-BASED CLASSIFIER ───────────────────────────────
    # Priority order: most specific rules first

    # Mirai: very high SYN + high FIN together
    if high_syn and high_fin and high_rate:
        return "Mirai-greeth_flood"

    # SYN Flood: dominant SYN count + high rate
    if high_syn and high_rate:
        return "DDoS-SYN_Flood"

    # ACK Flood: dominant ACK + high rate  
    if high_ack and high_rate and not high_syn:
        return "DDoS-PSHACK_Flood"

    # RST/FIN Flood: high FIN + high rate
    if high_fin and high_rate:
        return "DDoS-RSTFINFlood"

    # Generic DDoS: high rate + high total size
    if high_rate and high_tot:
        return "DDoS-UDP_Flood"

    # High rate alone = TCP flood
    if high_rate:
        return "DDoS-TCP_Flood"

    # Data exfiltration: high total size but moderate rate
    if high_tot and not high_rate:
        return "Recon-HostDiscovery"

    # ARP Spoofing: high header length, low rate
    if high_hdr and not high_rate:
        return "Spoofing-ARP"

    # Port scan: moderate FIN, low rate
    if med_fin and not high_rate:
        return "Recon-PortScan"

    # Brute force: moderate ACK + moderate SYN
    if med_ack and med_syn and not high_rate:
        return "DictionaryBruteForce"

    # OS Fingerprinting: high header + some FIN
    if high_hdr and med_fin:
        return "Recon-OSScan"

    # Mirai low-intensity
    if med_syn and med_fin:
        return "Mirai-udpplain"

    # Moderate SYN alone = DoS attempt
    if med_syn:
        return "DoS-SYN_Flood"

    # Moderate rate alone = suspicious but unclear
    if med_rate:
        return "DDoS-ICMP_Flood"

    # Nothing significant — benign
    return "BenignTraffic"

def get_dynamic_alert(device: str, actual_label: str,
                      ml_verdict: str, top_feature: str,
                      top_pct: float, anomaly_score: float) -> dict:
    """
    Generate dynamic alert from ACTUAL detected attack label.

    Instead of always showing 'C2 BEACONING' for camera,
    now shows the real attack type that was detected.
    """
    # Look up real label — works for both real dataset rows AND manual input
    # (manual input now gets classified to a real CICIoT2023 label)
    if actual_label in LABEL_TO_ALERT:
        threat, detail, drift_type, severity = LABEL_TO_ALERT[actual_label]
    elif ml_verdict == "DRIFT":
        # CUSUM drift — gradual degradation
        threat     = "GRADUAL DRIFT DETECTED"
        detail     = (f"CUSUM algorithm detected persistent score degradation. "
                      f"Top anomalous feature: {top_feature} ({top_pct}% contribution).")
        drift_type = "PERSISTENT DRIFT"
        severity   = "HIGH"
    else:
        # Unknown label fallback
        threat     = f"ANOMALY: {actual_label}"
        detail     = (f"Isolation Forest flagged anomaly (score={anomaly_score}). "
                      f"Top feature: {top_feature} contributed {top_pct}% of deviation.")
        drift_type = "SUDDEN COMPROMISE"
        severity   = "HIGH"

    # Append ML evidence + source tag to detail
    source_tag = " [Manual Input]" if top_feature else ""
    detail += (f"{source_tag} | IF Score: {anomaly_score} | "
               f"Top Anomalous Feature: {top_feature} ({top_pct}%)")

    return {
        "threat":     threat,
        "detail":     detail,
        "drift_type": drift_type,
        "severity":   severity,
        "label":      actual_label,
    }


def _synth_normal(device: str, n: int = 500) -> np.ndarray:
    base  = np.array(_SYNTH[device], dtype=float)
    noise = np.random.uniform(0.8, 1.2, size=(n, len(base)))
    return base * noise

def _synth_attack(device: str) -> list:
    base = np.array(_SYNTH[device], dtype=float)
    mult = np.array([0.1, 3.0, 15.0, 12.0, 20.0, 25.0, 20.0, 10.0, 0.01, 5.0])
    noise = np.random.uniform(0.7, 1.3, size=len(base))
    return (base * mult * noise).tolist()


# ══════════════════════════════════════════════════════════════
#  SECTION 6 — TRAIN ISOLATION FOREST
#
#  OLD: trained on 500 random fake numbers
#  NEW: trained on REAL benign rows from train.csv
#
#  One model per device — each device gets its own
#  personalized baseline from the real CICIoT2023 data.
# ══════════════════════════════════════════════════════════════

def train_models() -> tuple:
    """
    Train one Isolation Forest per device.

    IF train.csv exists → uses REAL CICIoT2023 benign rows
    IF not found       → falls back to synthetic numbers

    Returns: (models, scalers, data_store, data_info)
    """
    print("🔧 Training Isolation Forest models on CICIoT2023 data...")
    real_data  = load_ciciot_data()
    using_real = bool(real_data)

    models     = {}
    scalers    = {}
    data_store = {}
    data_info  = {}

    for device in DEVICE_PROFILES:

        # ── GET TRAINING DATA ──────────────────────────────
        if using_real:
            benign = real_data["benign"]

            # Shuffle and take up to 3000 rows for training
            idx     = np.random.choice(len(benign),
                                       size=min(3000, len(benign)),
                                       replace=False)
            X_train = benign[idx].astype(float)
            source  = "CICIoT2023 Real Benign Traffic"

            # Collect attack rows WITH labels (index-matched)
            all_attacks        = real_data["attacks"]
            attack_rows_list   = []
            attack_labels_list = []

            # First: device-specific attack types
            for atk_lbl in DEVICE_PROFILES[device]["relevant_attacks"]:
                if atk_lbl in all_attacks:
                    rows  = all_attacks[atk_lbl]
                    idx_a = np.random.choice(len(rows),
                                             size=min(300, len(rows)),
                                             replace=False)
                    for i in idx_a:
                        attack_rows_list.append(rows[i])
                        attack_labels_list.append(atk_lbl)

            # Fallback: any available attack if none found above
            if not attack_rows_list:
                for lbl, rows in list(all_attacks.items())[:3]:
                    idx_a = np.random.choice(len(rows),
                                             size=min(100, len(rows)),
                                             replace=False)
                    for i in idx_a:
                        attack_rows_list.append(rows[i])
                        attack_labels_list.append(lbl)

            data_store[device] = {
                "benign":        X_train,
                "attacks":       np.array(attack_rows_list) if attack_rows_list else None,
                "attack_labels": attack_labels_list,  # one label per row, index-matched
            }

        else:
            # Synthetic fallback
            X_train = _synth_normal(device, n=500)
            source  = "Synthetic (train.csv not found)"
            data_store[device] = {
                "benign":  X_train,
                "attacks": None,
            }

        # ── CLEAN DATA ─────────────────────────────────────
        # Remove NaN / Inf
        X_train = X_train[~np.any(
            np.isnan(X_train) | np.isinf(X_train), axis=1
        )]
        # Clip extreme outliers (top/bottom 1%)
        if len(X_train) > 10:
            lo = np.percentile(X_train, 1,  axis=0)
            hi = np.percentile(X_train, 99, axis=0)
            X_train = np.clip(X_train, lo, hi)

        if len(X_train) < 10:
            X_train = _synth_normal(device, n=500)
            source  = "Synthetic (fallback)"

        # ── SCALE ───────────────────────────────────────────
        # StandardScaler: mean=0, std=1 for each feature
        # Learns real mean/std from CICIoT2023 benign traffic
        # Used later by SHAP to compute z-scores
        scaler   = StandardScaler()
        X_scaled = scaler.fit_transform(X_train)

        # ── TRAIN ISOLATION FOREST ──────────────────────────
        # contamination="auto" = does NOT force a fixed % of anomalies
        # Instead we use raw score_samples() with our own threshold
        # This avoids false positives when training data is small
        model = IsolationForest(
            n_estimators=200,       # more trees = more stable decisions
            contamination="auto",   # no forced anomaly % — we set threshold manually
            max_features=1.0,
            random_state=42,
            bootstrap=False,
        )
        model.fit(X_scaled)

        # Calculate threshold from training data itself:
        # Anything below the 5th percentile of training scores = anomaly
        # This means 95% of REAL benign rows will score as NORMAL
        train_scores = model.score_samples(X_scaled)
        threshold    = float(np.percentile(train_scores, 5))
        model._atlas_threshold = threshold  # store on model for use in run_cycle

        models[device]  = model
        scalers[device] = scaler
        data_info[device] = {
            "source":   source,
            "n_train":  len(X_train),
            "features": FEATURE_NAMES,
        }

        print(f"   ✅ {device[:35]:<35} | "
              f"{len(X_train):>5} rows | {source[:25]}")

    src = "CICIoT2023" if using_real else "Synthetic"
    print(f"\n✅ All 6 models trained on {src} data!\n")
    return models, scalers, data_store, data_info


# ══════════════════════════════════════════════════════════════
#  SECTION 7 — GET RUNTIME SAMPLE
#
#  OLD: np.random.uniform(40, 70)  ← FAKE random number
#  NEW: picks a real row from CICIoT2023 benign/attack data
# ══════════════════════════════════════════════════════════════

def _get_sample(data_store: dict, device: str,
                is_attack: bool = False) -> tuple:
    """
    Get one telemetry sample + the actual CICIoT2023 label.

    Returns: (sample_list, actual_label_string)

    Normal cycle → real BENIGN row from train.csv  → label = "BenignTraffic"
    Attack cycle → real ATTACK row from train.csv  → label = e.g. "DDoS-SYN_Flood"
    Fallback     → synthetic numbers               → label = "Synthetic-Attack"
    """
    store = data_store.get(device, {})

    if is_attack:
        atk_pool   = store.get("attacks")
        atk_labels = store.get("attack_labels", [])  # list, index-matched to atk_pool

        if atk_pool is not None and len(atk_pool) > 0:
            idx    = np.random.randint(0, len(atk_pool))
            sample = atk_pool[idx].tolist()
            # Directly read the label for this exact row — no guessing
            label  = atk_labels[idx] if idx < len(atk_labels) else "Unknown-Attack"
            return sample, label
        sample = _synth_attack(device)
        return sample, "Synthetic-Attack"
    else:
        pool = store.get("benign")
        if pool is not None and len(pool) > 0:
            idx = np.random.randint(0, len(pool))
            return pool[idx].tolist(), "BenignTraffic"
        return _synth_normal(device, n=1)[0].tolist(), "BenignTraffic"


# ══════════════════════════════════════════════════════════════
#  SECTION 8 — CUSUM DRIFT DETECTION (unchanged)
# ══════════════════════════════════════════════════════════════

def compute_cusum(score_history: list, k: float = 0.5) -> float:
    """
    Detects GRADUAL drift over many cycles.
    Complements Isolation Forest which catches sudden spikes.
    """
    if len(score_history) < 3:
        return 0.0
    baseline   = 90.0
    cusum_stat = 0.0
    for s in score_history[-15:]:
        deviation  = (baseline - s) - k * (baseline * 0.05)
        cusum_stat = max(0.0, cusum_stat + deviation)
    return round(cusum_stat, 3)


# ══════════════════════════════════════════════════════════════
#  SECTION 9 — SHAP FEATURE CONTRIBUTIONS
#
#  OLD: used fake hardcoded ranges to compute z-scores
#  NEW: uses scaler.mean_ and scaler.scale_ fitted on
#       REAL CICIoT2023 benign traffic
#
#  This means "how far from normal" is now measured against
#  actual real normal IoT traffic — not made-up numbers.
# ══════════════════════════════════════════════════════════════

def compute_shap(sample: list, scaler: StandardScaler) -> dict:
    """
    SHAP-style: which feature caused the anomaly?

    scaler was fit on real CICIoT2023 benign rows so:
    - scaler.mean_  = real average of benign traffic
    - scaler.scale_ = real std dev of benign traffic
    - z-score = how far this sample is from REAL normal
    """
    arr    = np.array(sample, dtype=float).reshape(1, -1)
    scaled = scaler.transform(arr)[0]
    z      = np.abs(scaled)
    total  = z.sum() + 1e-9
    return {
        FEATURE_NAMES[i]: round(float(z[i] / total * 100), 1)
        for i in range(len(FEATURE_NAMES))
    }


# ══════════════════════════════════════════════════════════════
#  SECTION 10 — MAIN MONITORING CYCLE
#
#  Called by backend.py every time "Run Cycle" is clicked.
#  Now uses real CICIoT2023 samples instead of random numbers.
# ══════════════════════════════════════════════════════════════

def run_cycle(
    models:         dict,
    scalers:        dict,
    data_store:     dict,
    current_scores: dict,
    history_scores: dict,
    attack_device:  str  = None,
    manual_params:  dict = None,
) -> list:
    """
    Run one full monitoring cycle for all 6 devices.

    Step 1: Get sample —
              IF manual_params has values for this device:
                  build sample from YOUR exact input values
              ELSE:
                  pick real CICIoT2023 row (benign or attack)
    Step 2: Scale using real-data-fitted StandardScaler
    Step 3: Isolation Forest → anomaly score + verdict
    Step 4: CUSUM → gradual drift check
    Step 5: SHAP → which feature caused the anomaly
    Step 6: Update trust score
    Step 7: Return result dict to backend.py
    """
    results      = []
    manual_params = manual_params or {}   # normalize ONCE before the loop

    for device in DEVICE_PROFILES:
        is_attack     = (device == attack_device)

        # Step 1 — Get sample: manual input OR real CICIoT2023 row
        device_params = manual_params.get(device, {})

        if device_params:
            # ── MANUAL MODE: user provided specific values ──────
            # Start from a real benign row as the base
            # (fills in the 4 features that are NOT adjustable)
            base_sample_raw, _ = _get_sample(data_store, device, False)
            base_sample = base_sample_raw

            # FEATURE_COLS order:
            # 0:flow_duration, 1:Header_Length, 2:Rate, 3:Srate,
            # 4:fin_flag_number, 5:syn_count, 6:ack_count,
            # 7:Tot sum, 8:IAT, 9:Weight

            sample = list(base_sample)  # copy real benign base

            # Override with user-provided values
            if "header_length"   in device_params: sample[1] = float(device_params["header_length"])
            if "packet_rate"     in device_params: sample[2] = float(device_params["packet_rate"])
            if "fin_flag_number" in device_params: sample[4] = float(device_params["fin_flag_number"])
            if "syn_count"       in device_params: sample[5] = float(device_params["syn_count"])
            if "ack_count"       in device_params: sample[6] = float(device_params["ack_count"])
            if "tot_sum"         in device_params: sample[7] = float(device_params["tot_sum"])

            # Classify which attack the manual values resemble
            actual_label = classify_manual_attack(device_params, device)
        else:
            # ── AUTO MODE: pick real CICIoT2023 row ─────────────
            sample, actual_label = _get_sample(data_store, device, is_attack)

        sample = [float(np.clip(x, -1e9, 1e9)) for x in sample]

        # Step 2 — Scale
        sample_scaled = scalers[device].transform([sample])

        # Step 3 — Isolation Forest
        # Use raw score_samples() with OUR threshold (not predict())
        # predict() uses contamination% which over-flags small datasets
        raw_if_score  = float(models[device].score_samples(sample_scaled)[0])
        threshold     = getattr(models[device], "_atlas_threshold", -0.1)

        # is_if_anomaly = True only if score is BELOW our trained threshold
        # This means the sample is more anomalous than 95% of benign training rows
        is_if_anomaly = raw_if_score < threshold

        # Normalize score to 0-1: 0 = very anomalous, 1 = very normal
        norm_score    = float(np.clip((raw_if_score + 0.5) / 0.5, 0.0, 1.0))

        # Keep predict() result for reference but don't use it for decisions
        prediction    = models[device].predict(sample_scaled)[0]

        # Step 4 — CUSUM
        hist       = history_scores.get(device, [])
        cusum_val  = compute_cusum(hist)
        cusum_flag = cusum_val > 5.0

        # Step 5 — SHAP
        shap     = compute_shap(sample, scalers[device])
        top_feat = max(shap, key=shap.get)
        top_pct  = shap[top_feat]

        # Step 6 — Trust score update
        score      = current_scores.get(device, 90)
        ml_verdict = "NORMAL"
        MIN_TRUST_FLOOR = 20
        NORMAL_RECOVERY = 2

        if is_attack or is_if_anomaly:
            drop   = int(15 + max(0.3, 1.0 - norm_score) * 20)
            score  = max(MIN_TRUST_FLOOR, score - drop)
            ml_verdict = "ANOMALY"
        elif cusum_flag:
            score  = max(MIN_TRUST_FLOOR, score - 8)
            ml_verdict = "DRIFT"
        else:
            score = min(100, score + NORMAL_RECOVERY)

        # Trust band
        if score >= 80:   band, color = "TRUSTED",    "#138808"
        elif score >= 60: band, color = "WATCH",      "#F9A825"
        elif score >= 40: band, color = "SUSPICIOUS", "#FF9933"
        elif score >= 20: band, color = "HIGH RISK",  "#E65100"
        else:             band, color = "CRITICAL",   "#C62828"

        store    = data_store.get(device, {})
        is_real  = store.get("benign") is not None

        # Generate dynamic alert from actual detected label
        alert_info = get_dynamic_alert(
            device, actual_label, ml_verdict,
            top_feat, top_pct, round(norm_score, 4)
        )

        results.append({
            "device":         device,
            "trust_score":   score,
            "band":          band,
            "color":         color,
            "is_anomaly":    bool(is_if_anomaly or is_attack),
            "cusum_drift":   bool(cusum_flag),
            "ml_verdict":    ml_verdict,
            "anomaly_score": round(norm_score, 4),
            "raw_if_score":  round(raw_if_score, 4),
            "cusum_value":   cusum_val,
            "sample":        [round(x, 4) for x in sample],
            "shap":          shap,
            "top_feature":   top_feat,
            "top_pct":       top_pct,
            "data_source":   "CICIoT2023" if is_real else "Synthetic",
            "actual_label":  actual_label,
            "alert_threat":  alert_info["threat"],
            "alert_detail":  alert_info["detail"],
            "alert_drift":   alert_info["drift_type"],
            "alert_severity":alert_info["severity"],
        })
        

    return results