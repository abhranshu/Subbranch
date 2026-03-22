export function getScoreColor(s) {
  if (s >= 80) return "#138808";
  if (s >= 60) return "#F9A825";
  if (s >= 40) return "#FF9933";
  if (s >= 20) return "#E65100";
  return "#C62828";
}

export function getCardClass(s) {
  if (s >= 80) return "trusted";
  if (s >= 60) return "watch";
  if (s >= 40) return "suspicious";
  if (s >= 20) return "high-risk";
  return "critical";
}

export function getBadge(s) {
  if (s >= 80) return ["badge-trusted", "Trusted"];
  if (s >= 60) return ["badge-watch", "Watch"];
  if (s >= 40) return ["badge-suspicious", "Suspicious"];
  if (s >= 20) return ["badge-high-risk", "High Risk"];
  return ["badge-critical", "Critical"];
}

export function getThreatLevel(devices) {
  const min = Math.min(...devices.map((d) => d.trust_score));
  if (min < 20) return ["CRITICAL", "threat-critical"];
  if (min < 60) return ["ELEVATED", "threat-elevated"];
  return ["NOMINAL", "threat-nominal"];
}
