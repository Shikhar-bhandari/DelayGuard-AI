import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getAlerts, agentScan } from "../api/client";
import { RiskBadge } from "../components/RiskBadge";
import { Card, KpiCard, SectionTitle } from "../components/Card";
import Markdown from "../components/Markdown";
import {
  AlertTriangle, CheckCircle, Bot, Loader,
  ChevronDown, ChevronUp, Wrench, Sparkles, ArrowRight,
} from "lucide-react";

export default function Alerts() {
  const [data, setData]               = useState(null);
  const [scan, setScan]               = useState(null);
  const [scanLoading, setScanLoading] = useState(false);
  const [showTools, setShowTools]     = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    getAlerts().then(setData);
    // Restore previous scan from localStorage
    try {
      const cached = localStorage.getItem("dg_last_scan");
      if (cached) setScan(JSON.parse(cached));
    } catch {}
  }, []);

  async function runScan() {
    setScanLoading(true);
    window.dispatchEvent(new Event("ai-start"));
    try {
      const res = await agentScan();
      setScan(res);
      localStorage.setItem("dg_last_scan", JSON.stringify(res));
    } catch {
      setScan({ summary: "Scan failed — check the backend is running.", tool_calls: [], source: "error" });
    } finally {
      setScanLoading(false);
      window.dispatchEvent(new Event("ai-end"));
    }
  }

  if (!data) return (
    <div className="p-8 animate-pulse">
      <div className="h-8 bg-surface-elevated rounded w-64" />
    </div>
  );

  const { alerts } = data;
  const escalated  = alerts.filter(a => a.escalation === "escalated");
  const auto       = alerts.filter(a => a.escalation === "auto_mitigated");
  const totalExp   = alerts.reduce((s, a) => s + a.financial_exposure, 0);

  // Top 3 priority alerts for AI intelligence section
  const top3 = [...escalated]
    .sort((a, b) => b.financial_exposure - a.financial_exposure)
    .slice(0, 3);

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-display font-semibold text-text-primary">Alert Centre</h1>
        <p className="text-text-dim text-sm mt-1">
          DelayGuard acts autonomously on low-stakes risks · escalates to PM only when judgment is needed
        </p>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-8">
        <KpiCard label="Escalated to PM" value={escalated.length} sub="require human decision" accent />
        <KpiCard label="Auto-Mitigated"  value={auto.length}      sub="handled autonomously" />
        <KpiCard label="Total at Stake"  value={fmt(totalExp)}    sub="across flagged projects" />
      </div>

      {/* ── AI Agent Scan ─────────────────────────────────────────────────── */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Bot className="w-4 h-4 text-cbre-accent" />
            <SectionTitle>AI Agent Scan</SectionTitle>
          </div>
          <button
            onClick={runScan}
            disabled={scanLoading}
            className="flex items-center gap-2 px-4 py-2 bg-cbre-accent text-cbre-green text-sm font-semibold rounded-lg hover:bg-cbre-accent/80 transition-colors disabled:opacity-50"
          >
            {scanLoading
              ? <><Loader className="w-3.5 h-3.5 animate-spin" /> Scanning…</>
              : <><Bot className="w-3.5 h-3.5" /> Run Agent Scan</>
            }
          </button>
        </div>

        {!scan && !scanLoading && (
          <Card className="p-5 border-dashed">
            <p className="text-sm text-text-dim text-center">
              Click <span className="font-medium text-text-secondary">Run Agent Scan</span> — the AI agent will
              autonomously review all active projects, call the risk engine, and surface the top 3 priorities with
              recommended actions.
            </p>
          </Card>
        )}

        {scan && (
          <Card className="p-5 border-l-4 border-cbre-accent">
            <div className="flex items-start gap-3">
              <Bot className="w-5 h-5 text-cbre-accent shrink-0 mt-0.5" />
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <p className="text-sm font-medium text-text-primary">Agent Analysis</p>
                  {scan.source && (
                    <span className="text-xs text-text-dim bg-surface-elevated px-2 py-0.5 rounded-full">
                      via {scan.source}
                    </span>
                  )}
                  {scan.tool_calls?.length > 0 && (
                    <button
                      onClick={() => setShowTools(s => !s)}
                      className="flex items-center gap-1 text-xs text-text-dim hover:text-cbre-accent transition-colors ml-auto"
                    >
                      <Wrench className="w-3 h-3" />
                      {scan.tool_calls.length} tool calls
                      {showTools ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                    </button>
                  )}
                </div>

                {showTools && scan.tool_calls?.length > 0 && (
                  <div className="mb-3 space-y-1">
                    {scan.tool_calls.map((tc, i) => (
                      <div key={i} className="bg-surface-elevated border border-border-subtle rounded-lg px-3 py-2 text-xs">
                        <span className="font-mono text-cbre-accent font-medium">{tc.tool}</span>
                        <span className="text-text-dim ml-2">→</span>
                        <span className="text-text-secondary ml-2">{tc.result_summary}</span>
                      </div>
                    ))}
                  </div>
                )}

                <Markdown>{scan.summary}</Markdown>
              </div>
            </div>
          </Card>
        )}
      </div>

      {/* ── AI Priority Intelligence (post-scan only) ─────────────────────── */}
      {scan && top3.length > 0 && (
        <div className="mb-8">
          <div className="flex items-center gap-2 mb-3">
            <Sparkles className="w-4 h-4 text-cbre-accent" />
            <SectionTitle>AI Priority Intelligence</SectionTitle>
          </div>
          <div className="grid grid-cols-3 gap-4">
            {top3.map((a, idx) => (
              <div
                key={a.milestone_id}
                className="bg-surface-card border border-border-subtle rounded-xl p-4 hover:border-cbre-accent/40 cursor-pointer transition-all group"
                onClick={() => navigate(`/project/${a.project_id}`)}
              >
                <div className="flex items-center gap-2 mb-3">
                  <span className="w-6 h-6 rounded-full bg-cbre-accent text-cbre-green text-xs font-bold flex items-center justify-center shrink-0">
                    {idx + 1}
                  </span>
                  <RiskBadge level={a.risk_level} />
                </div>
                <p className="text-sm font-semibold text-text-primary group-hover:text-cbre-accent transition-colors leading-tight mb-0.5">
                  {a.project_name}
                </p>
                <p className="text-xs text-text-dim mb-2">{a.client}</p>
                <p className="text-xs text-text-secondary leading-relaxed mb-3 line-clamp-2">
                  {idx === 0 && scan.structured_assessment?.key_risk_driver
                    ? scan.structured_assessment.key_risk_driver
                    : a.story ?? a.milestone_name}
                </p>
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-risk-critical">{a.financial_exposure_fmt}</span>
                  <span className="flex items-center gap-1 text-xs text-cbre-accent">
                    View <ArrowRight className="w-3 h-3" />
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── All Active Alerts ─────────────────────────────────────────────── */}
      {escalated.length > 0 && (
        <>
          <div className="flex items-center gap-2 mb-3">
            <AlertTriangle className="w-4 h-4 text-risk-critical" />
            <SectionTitle>All Active Alerts</SectionTitle>
          </div>
          <div className="space-y-3 mb-8">
            {escalated.map(a => <AlertRow key={a.milestone_id} alert={a} navigate={navigate} />)}
          </div>
        </>
      )}

      {/* ── Auto-mitigated ───────────────────────────────────────────────── */}
      {auto.length > 0 && (
        <>
          <div className="flex items-center gap-2 mb-3">
            <CheckCircle className="w-4 h-4 text-risk-low" />
            <SectionTitle>Auto-Mitigated — Logged, PM Notified</SectionTitle>
          </div>
          <div className="space-y-3">
            {auto.map(a => <AlertRow key={a.milestone_id} alert={a} navigate={navigate} dimmed />)}
          </div>
        </>
      )}
    </div>
  );
}

function AlertRow({ alert: a, navigate, dimmed = false }) {
  return (
    <Card
      className={`p-4 ${dimmed ? "opacity-50" : "hover:border-cbre-accent/30"} transition-all cursor-pointer`}
      onClick={() => navigate(`/project/${a.project_id}`)}
    >
      <div className="flex items-center gap-4">
        <div className="shrink-0">
          <RiskBadge level={a.risk_level} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-text-primary truncate hover:text-cbre-accent transition-colors">
            {a.project_name}
          </p>
          <p className="text-xs text-text-dim mt-0.5">
            {a.client} · {a.region} · <span className="font-medium text-text-secondary">{a.milestone_name}</span>
            {a.delay_days > 0 && <span className="text-risk-high"> (+{a.delay_days}d)</span>}
          </p>
          {a.story && <p className="text-xs text-cbre-accent/70 mt-1">{a.story}</p>}
        </div>
        <div className="text-right shrink-0">
          <p className="font-bold text-text-primary">{a.financial_exposure_fmt}</p>
          <p className="text-xs text-text-dim">exposure</p>
        </div>
        <div className={`shrink-0 flex items-center gap-2 text-xs font-medium px-3 py-1.5 rounded-full border ${
          a.escalation === "escalated"
            ? "bg-risk-critical/10 text-risk-critical border-risk-critical/20"
            : "bg-risk-low/10 text-risk-low border-risk-low/20"
        }`}>
          {a.escalation === "escalated"
            ? <AlertTriangle className="w-3 h-3" />
            : <CheckCircle   className="w-3 h-3" />
          }
          {a.action_label}
        </div>
      </div>
    </Card>
  );
}

function fmt(n) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000)     return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}
