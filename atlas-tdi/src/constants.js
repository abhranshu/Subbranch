// Production backend on Render · local dev falls back to localhost
export const API = import.meta.env.VITE_API_URL || "https://subbranch.onrender.com";

export const DEVICE_ICONS = {
  "Border Surveillance Camera": { icon: "📷", bg: "#E3F2FD", color: "#1565C0" },
  "Perimeter Radar Sensor": { icon: "📡", bg: "#F3E5F5", color: "#6A1B9A" },
  "Base Access Control Lock": { icon: "🔒", bg: "#E8F5E9", color: "#2E7D32" },
  "Drone Communication Unit": { icon: "🚁", bg: "#FFF3E0", color: "#E65100" },
  "Environmental Threat Sensor": { icon: "🌡", bg: "#E0F7FA", color: "#00695C" },
  "Secure Command Hub": { icon: "🖥", bg: "#FCE4EC", color: "#880E4F" },
};

export const DEVICE_ICON_MAP = {
  "Border Surveillance Camera": "📷",
  "Perimeter Radar Sensor": "📡",
  "Base Access Control Lock": "🔒",
  "Drone Communication Unit": "🚁",
  "Environmental Threat Sensor": "🌡",
  "Secure Command Hub": "🖥",
};

export const PARAM_FIELDS = [
  {
    key: "header_length",
    label: "Header Length",
    unit: "bytes",
    min: 0, max: 2000, step: 1,
    normal_max: 200, danger: 500,
    desc: "Packet header size. High = abnormal packet structure (DDoS/spoofing).",
  },
  {
    key: "packet_rate",
    label: "Packet Rate",
    unit: "pps",
    min: 0, max: 50000, step: 10,
    normal_max: 1000, danger: 5000,
    desc: "Packets per second. Extreme spikes = DDoS flood attacks.",
  },
  {
    key: "fin_flag_number",
    label: "FIN Flag Count",
    unit: "flags",
    min: 0, max: 500, step: 1,
    normal_max: 10, danger: 50,
    desc: "TCP FIN flags. High = port scanning or teardown attacks.",
  },
  {
    key: "syn_count",
    label: "SYN Count",
    unit: "pkts",
    min: 0, max: 5000, step: 1,
    normal_max: 50, danger: 200,
    desc: "TCP SYN packets. Thousands = SYN flood attack.",
  },
  {
    key: "ack_count",
    label: "ACK Count",
    unit: "pkts",
    min: 0, max: 5000, step: 1,
    normal_max: 100, danger: 300,
    desc: "TCP ACK packets. High = ACK flood or aggressive scanning.",
  },
  {
    key: "tot_sum",
    label: "Total Packet Size",
    unit: "bytes",
    min: 0, max: 1000000, step: 100,
    normal_max: 50000, danger: 200000,
    desc: "Total bytes in flow. Very high = data exfiltration or flooding.",
  },
];

export const DEFAULT_PARAMS = Object.fromEntries(PARAM_FIELDS.map((f) => [f.key, 0]));
