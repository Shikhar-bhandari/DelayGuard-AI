const COLORS = {
  critical: { bg: "bg-risk-critical/10", text: "text-risk-critical", dot: "#C0392B", border: "border-risk-critical/30" },
  high:     { bg: "bg-risk-high/10",     text: "text-risk-high",     dot: "#E67E22", border: "border-risk-high/30"     },
  medium:   { bg: "bg-risk-medium/10",   text: "text-risk-medium",   dot: "#D4AC0D", border: "border-risk-medium/30"   },
  low:      { bg: "bg-risk-low/10",      text: "text-risk-low",      dot: "#27AE60", border: "border-risk-low/30"      },
};

export function RiskBadge({ level, size = "sm" }) {
  const c = COLORS[level] ?? COLORS.low;
  const sz = size === "lg" ? "px-3 py-1 text-sm font-semibold" : "px-2 py-0.5 text-xs font-medium";
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border ${c.bg} ${c.text} ${c.border} ${sz} uppercase tracking-wide`}>
      <span className="w-1.5 h-1.5 rounded-full" style={{ background: c.dot }} />
      {level}
    </span>
  );
}

export function riskDot(level) {
  return COLORS[level]?.dot ?? "#27AE60";
}
