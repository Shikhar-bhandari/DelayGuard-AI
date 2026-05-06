import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getProjects } from "../api/client";
import { RiskBadge, riskDot } from "../components/RiskBadge";
import { KpiCard, SectionTitle } from "../components/Card";
import { ChevronUp, ChevronDown, ArrowRight, Sparkles } from "lucide-react";

const TYPE_PILLS = {
  Construction: "bg-cbre-green/20 text-cbre-accent border border-cbre-accent/20",
  FM:           "bg-cbre-accent/15 text-cbre-accent border border-cbre-accent/20",
  IT:           "bg-surface-elevated text-text-secondary border border-border-subtle",
};

export default function Portfolio() {
  const [data, setData]     = useState(null);
  const [filter, setFilter] = useState("All");
  const [sort, setSort]     = useState({ col: "financial_exposure", dir: "desc" });
  const [aiScan, setAiScan] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    getProjects().then(d => {
      setData(d);
      if (d?.projects) localStorage.setItem("dg_portfolio", JSON.stringify(d.projects));
    });
    try {
      const cached = localStorage.getItem("dg_last_scan");
      if (cached) setAiScan(JSON.parse(cached));
    } catch {}
  }, []);

  if (!data) return <LoadingSkeleton />;

  const projects = data.projects;
  const filtered = filter === "All" ? projects : projects.filter(p => p.type === filter);

  const sorted = [...filtered].sort((a, b) => {
    const av = a[sort.col] ?? 0, bv = b[sort.col] ?? 0;
    return sort.dir === "desc" ? bv - av : av - bv;
  });

  const totalExposure = projects.reduce((s, p) => s + p.financial_exposure, 0);
  const critical      = projects.filter(p => p.risk_level === "critical").length;
  const avgProb       = (projects.reduce((s, p) => s + p.delay_probability, 0) / projects.length * 100).toFixed(0);

  function toggleSort(col) {
    setSort(s => s.col === col ? { col, dir: s.dir === "desc" ? "asc" : "desc" } : { col, dir: "desc" });
  }

  const SortIcon = ({ col }) => {
    if (sort.col !== col) return <ChevronDown className="w-3 h-3 opacity-30" />;
    return sort.dir === "desc"
      ? <ChevronDown className="w-3 h-3 text-cbre-accent" />
      : <ChevronUp   className="w-3 h-3 text-cbre-accent" />;
  };

  const topProjectId = sorted[0]?.id;
  const aiChipText   = aiScan?.structured_assessment?.key_risk_driver;

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-display font-semibold text-text-primary">Portfolio Command Centre</h1>
        <p className="text-text-dim text-sm mt-1">
          Live risk view across all active projects · {projects.length} projects monitored
        </p>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        <KpiCard label="Total Exposure"        value={fmt(totalExposure)} sub="across active portfolio" accent />
        <KpiCard label="Critical Projects"     value={critical}           sub="require immediate action" />
        <KpiCard label="Avg Delay Probability" value={`${avgProb}%`}      sub="across all milestones" />
        <KpiCard label="Projects Monitored"    value={projects.length}    sub="active programmes" />
      </div>

      {/* Filter tabs */}
      <div className="flex gap-2 mb-5">
        {["All", "Construction", "FM", "IT"].map(t => (
          <button
            key={t}
            onClick={() => setFilter(t)}
            className={`px-4 py-1.5 rounded-full text-sm font-medium border transition-colors ${
              filter === t
                ? "bg-cbre-accent/10 text-cbre-accent border-cbre-accent/30"
                : "bg-surface-elevated text-text-secondary border-border-subtle hover:border-cbre-accent/30 hover:text-cbre-accent"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      <SectionTitle>Active Projects — Ranked by Financial Exposure</SectionTitle>

      {/* Table */}
      <div className="rounded-xl border border-border-subtle overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="bg-surface-elevated text-left border-b border-border-subtle">
              <th className="px-4 py-3 text-xs font-medium text-text-dim uppercase tracking-wide">Project</th>
              <th className="px-4 py-3 text-xs font-medium text-text-dim uppercase tracking-wide">Type</th>
              <th className="px-4 py-3 text-xs font-medium text-text-dim uppercase tracking-wide">Risk Level</th>
              <th
                className="px-4 py-3 text-xs font-medium text-text-dim uppercase tracking-wide cursor-pointer hover:text-cbre-accent transition-colors"
                onClick={() => toggleSort("financial_exposure")}
              >
                <span className="flex items-center gap-1">Exposure <SortIcon col="financial_exposure" /></span>
              </th>
              <th className="px-4 py-3 text-xs font-medium text-text-dim uppercase tracking-wide">Milestones</th>
              <th
                className="px-4 py-3 text-xs font-medium text-text-dim uppercase tracking-wide cursor-pointer hover:text-cbre-accent transition-colors"
                onClick={() => toggleSort("delay_probability")}
              >
                <span className="flex items-center gap-1">Delay Prob <SortIcon col="delay_probability" /></span>
              </th>
              <th className="px-4 py-3"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-subtle">
            {sorted.map(p => {
              const barPct      = Math.min(100, (p.financial_exposure / 600_000) * 100);
              const showAiChip  = aiChipText && p.id === topProjectId;
              const delayPct    = p.delay_probability;
              const delayColor  = delayPct > 0.6 ? "bg-risk-critical/10 text-risk-critical"
                                : delayPct > 0.4 ? "bg-risk-high/10 text-risk-high"
                                : delayPct > 0.25 ? "bg-risk-medium/10 text-risk-medium"
                                : "bg-risk-low/10 text-risk-low";
              return (
                <tr
                  key={p.id}
                  onClick={() => navigate(`/project/${p.id}`)}
                  className="group cursor-pointer hover:bg-surface-elevated transition-colors border-l-2 border-l-transparent hover:border-l-cbre-accent"
                >
                  <td className="px-4 py-3.5">
                    <p className="text-sm font-semibold text-text-primary group-hover:text-cbre-accent transition-colors">
                      {p.name}
                    </p>
                    <p className="text-xs text-text-dim mt-0.5">{p.client} · {p.region}</p>
                    {showAiChip && (
                      <div className="flex items-center gap-1 mt-1.5 bg-cbre-accent/10 text-cbre-accent rounded-full px-2 py-0.5 w-fit max-w-[220px]">
                        <Sparkles className="w-2.5 h-2.5 shrink-0" />
                        <span className="text-[10px] font-medium truncate">{aiChipText}</span>
                      </div>
                    )}
                  </td>
                  <td className="px-4 py-3.5">
                    <span className={`text-xs font-medium px-2.5 py-0.5 rounded-full ${TYPE_PILLS[p.type] ?? "bg-surface-elevated text-text-secondary border border-border-subtle"}`}>
                      {p.type}
                    </span>
                  </td>
                  <td className="px-4 py-3.5">
                    <RiskBadge level={p.risk_level} />
                  </td>
                  <td className="px-4 py-3.5">
                    <p className="text-sm font-semibold text-text-primary">{p.financial_exposure_fmt}</p>
                    <div className="h-1 bg-surface-elevated rounded-full mt-1.5 w-24 overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all"
                        style={{ width: `${barPct}%`, background: riskDot(p.risk_level) }}
                      />
                    </div>
                  </td>
                  <td className="px-4 py-3.5">
                    <p className="text-sm text-text-secondary">{p.delayed_milestones} / {p.total_milestones}</p>
                    <p className="text-xs text-text-dim">delayed</p>
                  </td>
                  <td className="px-4 py-3.5">
                    <div className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold ${delayColor}`}>
                      {(p.delay_probability * 100).toFixed(0)}%
                    </div>
                  </td>
                  <td className="px-4 py-3.5">
                    <button
                      onClick={e => { e.stopPropagation(); navigate(`/project/${p.id}`); }}
                      className="flex items-center gap-1 text-xs text-text-dim hover:text-cbre-accent transition-colors whitespace-nowrap"
                    >
                      View <ArrowRight className="w-3 h-3" />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function fmt(n) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000)     return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

function LoadingSkeleton() {
  return (
    <div className="p-8 animate-pulse">
      <div className="h-8 bg-surface-elevated rounded w-64 mb-2" />
      <div className="h-4 bg-surface-elevated rounded w-96 mb-8" />
      <div className="grid grid-cols-4 gap-4 mb-8">
        {[...Array(4)].map((_, i) => <div key={i} className="h-24 bg-surface-elevated rounded-xl" />)}
      </div>
      <div className="h-64 bg-surface-elevated rounded-xl" />
    </div>
  );
}
