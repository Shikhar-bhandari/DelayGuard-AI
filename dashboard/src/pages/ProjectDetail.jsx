import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import ReactFlow, { Background, Controls, Handle, Position } from "reactflow";
import "reactflow/dist/style.css";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer,
} from "recharts";
import { getProject, getNarration, agentRecover, submitFeedback } from "../api/client";
import { RiskBadge } from "../components/RiskBadge";
import { Card, KpiCard, SectionTitle } from "../components/Card";
import Markdown from "../components/Markdown";
import {
  ArrowLeft, Zap, Sliders, Loader, Bot,
  ChevronDown, ChevronUp, Wrench,
  ThumbsUp, ThumbsDown, CheckCircle, TrendingDown, DollarSign,
} from "lucide-react";

const STATUS_COLORS = {
  completed:   { bg: "#0D1F17", border: "#17E88F", text: "#17E88F" },
  in_progress: { bg: "#1A1200", border: "#FF9800", text: "#FF9800" },
  upcoming:    { bg: "#0A1410", border: "#1E3028", text: "#7B9E88" },
};
const RISK_NODE_COLORS = {
  critical: "#FF5252", high: "#FF9800", medium: "#FFC107", low: "#17E88F",
};

function MilestoneNode({ data }) {
  const s = STATUS_COLORS[data.status] ?? STATUS_COLORS.upcoming;
  const riskBorder = data.delay_probability > 0.6 ? RISK_NODE_COLORS.critical
    : data.delay_probability > 0.4 ? RISK_NODE_COLORS.high
    : s.border;

  return (
    <div
      className="rounded-lg text-xs shadow-sm min-w-[130px] max-w-[150px]"
      style={{ background: s.bg, border: `2px solid ${riskBorder}`, color: s.text, padding: "8px 10px" }}
    >
      <Handle type="target" position={Position.Left} style={{ background: riskBorder }} />
      <p className="font-semibold leading-tight mb-1">{data.name}</p>
      <p className="opacity-60 capitalize mb-1">{data.status?.replace("_", " ")}</p>
      {data.delay_days > 0 && (
        <p className="font-medium" style={{ color: RISK_NODE_COLORS.high }}>+{data.delay_days}d delay</p>
      )}
      <p className="opacity-60">{(data.delay_probability * 100).toFixed(0)}% risk</p>
      <Handle type="source" position={Position.Right} style={{ background: riskBorder }} />
    </div>
  );
}

const nodeTypes = { milestone: MilestoneNode };

function FeedbackButtons({ projectId, recType, voted, onVote }) {
  if (voted) {
    return (
      <span className="flex items-center gap-1 text-xs text-risk-low">
        <CheckCircle className="w-3 h-3" /> Feedback saved
      </span>
    );
  }
  return (
    <div className="flex items-center gap-1">
      <span className="text-xs text-text-dim mr-1">Helpful?</span>
      <button
        onClick={() => onVote("up")}
        className="p-1 rounded hover:bg-risk-low/10 text-text-dim hover:text-risk-low transition-colors"
        title="Yes, helpful"
      >
        <ThumbsUp className="w-3.5 h-3.5" />
      </button>
      <button
        onClick={() => onVote("down")}
        className="p-1 rounded hover:bg-risk-critical/10 text-text-dim hover:text-risk-critical transition-colors"
        title="Not helpful"
      >
        <ThumbsDown className="w-3.5 h-3.5" />
      </button>
    </div>
  );
}

function MilestoneHeatmap({ nodes }) {
  return (
    <div className="mb-2">
      <p className="text-[10px] text-text-dim mb-1.5 uppercase tracking-wide">Risk Heatmap</p>
      <div className="flex gap-1">
        {nodes.map(n => (
          <div
            key={n.id}
            title={`${n.name}: ${(n.delay_probability * 100).toFixed(0)}% risk`}
            className="flex-1 h-2 rounded-sm cursor-default transition-opacity hover:opacity-70"
            style={{ background: heatColor(n.delay_probability), minWidth: 18 }}
          />
        ))}
      </div>
      <div className="flex gap-1 mt-1">
        {nodes.map(n => (
          <div key={n.id} className="flex-1 text-center" style={{ minWidth: 18 }}>
            <span className="text-[8px] text-text-dim truncate block leading-none">
              {n.name.split(" ")[0]}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

function heatColor(prob) {
  if (prob > 0.6)  return "#FF5252";
  if (prob > 0.4)  return "#FF9800";
  if (prob > 0.25) return "#FFC107";
  return "#17E88F";
}

export default function ProjectDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData]                     = useState(null);
  const [selected, setSelected]             = useState(null);
  const [narration, setNarration]           = useState(null);
  const [narLoading, setNarLoading]         = useState(false);
  const [recover, setRecover]               = useState(null);
  const [recoverLoading, setRecoverLoading] = useState(false);
  const [showRecoverTools, setShowRecoverTools] = useState(false);
  const [isHighRisk, setIsHighRisk]         = useState(false);
  const [votes, setVotes]                   = useState({ narration: null, recover: null });

  async function handleVote(recType, vote) {
    try { await submitFeedback(id, recType, vote); } catch {}
    setVotes(v => ({ ...v, [recType]: vote }));
  }

  async function generateRecoveryPlan() {
    setRecoverLoading(true);
    setRecover(null);
    window.dispatchEvent(new Event("ai-start"));
    try {
      const res = await agentRecover(id);
      setRecover(res);
    } catch {
      setRecover({ recommendation: "Recovery plan failed — check the backend is running.", tool_calls: [], source: "error" });
    } finally {
      setRecoverLoading(false);
      window.dispatchEvent(new Event("ai-end"));
    }
  }

  useEffect(() => {
    getProject(id).then(d => {
      setData(d);
      const riskLevel = d.risk_summary?.risk_level;
      const highRisk  = ["critical", "high"].includes(riskLevel);
      setIsHighRisk(highRisk);

      // Auto-trigger recovery for critical/high risk
      if (highRisk) {
        setRecoverLoading(true);
        window.dispatchEvent(new Event("ai-start"));
        agentRecover(id)
          .then(setRecover)
          .catch(() => setRecover({ recommendation: "Recovery analysis unavailable.", tool_calls: [], source: "error" }))
          .finally(() => {
            setRecoverLoading(false);
            window.dispatchEvent(new Event("ai-end"));
          });
      }

      // Load narration
      setNarLoading(true);
      window.dispatchEvent(new Event("ai-start"));
      getNarration(id)
        .then(setNarration)
        .catch(() => setNarration({ narration: d?.project?.story ?? "Narration unavailable.", source: "template" }))
        .finally(() => {
          setNarLoading(false);
          window.dispatchEvent(new Event("ai-end"));
        });
    });
  }, [id]);

  const onNodeClick = useCallback((_, node) => setSelected(node.data), []);

  if (!data) return (
    <div className="p-8 animate-pulse">
      <div className="h-8 bg-surface-elevated rounded w-64" />
    </div>
  );

  const { project, risk_summary, nodes, edges, impact, impact_fmt, monte_carlo, propagation } = data;

  const rfNodes = nodes.map((n, i) => ({
    id:       n.id,
    type:     "milestone",
    position: { x: i * 175, y: 80 },
    data:     n,
  }));
  const rfEdges = edges.map((e, i) => ({
    id:       `e${i}`,
    source:   e.source,
    target:   e.target,
    animated: propagation && propagation[e.target],
    style:    { stroke: propagation && propagation[e.target] ? "#FF9800" : "#1E3028", strokeWidth: 2 },
  }));

  const mcChart = monte_carlo?.histogram?.map(b => ({
    range: `$${(b.range_start / 1000).toFixed(0)}K`,
    count: b.count,
  })) ?? [];

  // Scenario comparison bars (P10/P50/P90)
  const scenarioData = monte_carlo ? [
    { name: "Fast-track (P10)", value: monte_carlo.p10, color: "#17E88F" },
    { name: "Expected (P50)",   value: monte_carlo.p50, color: "#FFC107" },
    { name: "Worst Case (P90)", value: monte_carlo.p90, color: "#FF5252" },
  ] : [];

  // Savings calculation
  const currentExposure = impact?.total_exposure ?? 0;
  const recoveryCost    = recover?.structured_assessment?.estimated_recovery_cost ?? 0;
  const savingsValue    = recoveryCost > 0 ? Math.max(0, currentExposure - recoveryCost) : 0;
  const savingsPct      = currentExposure > 0 && savingsValue > 0
    ? Math.round((savingsValue / currentExposure) * 100) : 0;
  const roi             = recoveryCost > 0 && savingsValue > 0
    ? (savingsValue / recoveryCost).toFixed(1) : null;
  const showSavings     = recover && !recoverLoading && savingsValue > 0;

  return (
    <div className="p-8">
      {/* Back */}
      <button
        onClick={() => navigate("/")}
        className="flex items-center gap-1 text-sm text-text-dim hover:text-cbre-accent mb-6 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> Portfolio
      </button>

      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-display font-semibold text-text-primary">{project.name}</h1>
          <p className="text-text-dim text-sm mt-1">{project.client} · {project.region} · {project.type}</p>
        </div>
        <div className="flex items-center gap-3">
          <RiskBadge level={risk_summary.risk_level} size="lg" />
          <button
            onClick={() => navigate(`/project/${id}/whatif`)}
            className="flex items-center gap-2 px-4 py-2 bg-surface-elevated border border-border-subtle text-text-secondary text-sm font-medium rounded-lg hover:border-cbre-accent/40 hover:text-cbre-accent transition-colors"
          >
            <Sliders className="w-4 h-4" /> What-If Simulator
          </button>
          {!isHighRisk && (
            <button
              onClick={generateRecoveryPlan}
              disabled={recoverLoading}
              className="flex items-center gap-2 px-4 py-2 bg-cbre-accent text-cbre-green text-sm font-semibold rounded-lg hover:bg-cbre-accent/80 transition-colors disabled:opacity-60"
            >
              {recoverLoading
                ? <><Loader className="w-4 h-4 animate-spin" /> Analysing…</>
                : <><Bot className="w-4 h-4" /> Analyse Recovery</>
              }
            </button>
          )}
        </div>
      </div>

      {/* Savings Highlight Card */}
      {showSavings && (
        <div className="mb-6 bg-cbre-accent/10 border border-cbre-accent/30 rounded-xl p-5">
          <div className="flex items-center gap-2 mb-4">
            <DollarSign className="w-5 h-5 text-cbre-accent" />
            <p className="text-sm font-semibold text-cbre-accent">Potential Savings via Recovery Plan</p>
          </div>
          <div className="grid grid-cols-3 gap-4 mb-4">
            <div className="text-center">
              <p className="text-xs text-text-dim mb-1">Current Trajectory</p>
              <p className="text-2xl font-bold text-risk-critical">{fmt(currentExposure)}</p>
              <p className="text-xs text-text-dim">total exposure</p>
            </div>
            <div className="flex items-center justify-center">
              <div className="flex flex-col items-center gap-1">
                <TrendingDown className="w-7 h-7 text-cbre-accent" />
                <p className="text-xs text-text-secondary font-medium text-center">Recovery<br />Plan</p>
              </div>
            </div>
            <div className="text-center">
              <p className="text-xs text-text-dim mb-1">Recovery Investment</p>
              <p className="text-2xl font-bold text-cbre-accent">{fmt(recoveryCost)}</p>
              <p className="text-xs text-text-dim">one-time cost</p>
            </div>
          </div>
          <div className="flex items-center justify-center gap-8 pt-3 border-t border-cbre-accent/20">
            <div className="text-center">
              <p className="text-3xl font-bold text-cbre-accent">{fmt(savingsValue)}</p>
              <p className="text-xs text-text-secondary mt-0.5">potential savings ({savingsPct}% reduction)</p>
            </div>
            {roi && (
              <div className="text-center">
                <p className="text-3xl font-bold text-text-primary">{roi}×</p>
                <p className="text-xs text-text-secondary mt-0.5">estimated ROI</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* KPIs */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        <KpiCard label="Total Exposure"  value={impact_fmt?.total_exposure  ?? "—"} accent />
        <KpiCard label="LD Penalty"      value={impact_fmt?.ld_penalty      ?? "—"} />
        <KpiCard label="Overhead Cost"   value={impact_fmt?.overhead_cost   ?? "—"} />
        <KpiCard label="Revenue at Risk" value={impact_fmt?.revenue_at_risk ?? "—"} />
      </div>

      {/* AI Narration */}
      <SectionTitle>AI Impact Narrative</SectionTitle>
      <Card className="p-5 border-l-4 border-cbre-accent mb-6">
        <div className="flex items-start gap-3">
          <Zap className="w-5 h-5 text-cbre-accent shrink-0 mt-0.5" />
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-2">
              <p className="text-sm font-medium text-text-primary">DelayGuard Analysis</p>
              {narration?.source && (
                <span className="text-xs text-text-dim bg-surface-elevated px-2 py-0.5 rounded-full">
                  via {narration.source}
                </span>
              )}
              {!narLoading && narration?.narration && (
                <div className="ml-auto">
                  <FeedbackButtons
                    projectId={id} recType="narration"
                    voted={!!votes.narration}
                    onVote={(vote) => handleVote("narration", vote)}
                  />
                </div>
              )}
            </div>
            {narLoading ? (
              <div className="flex items-center gap-2 text-sm text-text-secondary">
                <Loader className="w-4 h-4 animate-spin text-cbre-accent" /> Generating analysis…
              </div>
            ) : (
              <Markdown>
                {narration?.narration ?? project.story ?? "AI narration will appear once GenAI layer is connected."}
              </Markdown>
            )}
          </div>
        </div>
      </Card>

      {/* Recovery Plan */}
      {(recoverLoading || recover) && (
        <div className="mb-6">
          <SectionTitle>AI Recovery Analysis</SectionTitle>
          <Card className="p-5 border-l-4 border-cbre-accent">
            {recoverLoading ? (
              <div className="flex items-center gap-3 text-sm text-text-secondary">
                <Loader className="w-4 h-4 animate-spin text-cbre-accent" />
                <div>
                  <p className="font-medium text-text-primary">Agent is simulating recovery scenarios…</p>
                  <p className="text-xs mt-0.5 text-text-dim">Running baseline, fast-track, and worst-case simulations</p>
                </div>
              </div>
            ) : recover && (
              <div className="flex items-start gap-3">
                <Bot className="w-5 h-5 text-cbre-accent shrink-0 mt-0.5" />
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2 flex-wrap">
                    <p className="text-sm font-medium text-text-primary">Recovery Analysis</p>
                    {recover.source && (
                      <span className="text-xs text-text-dim bg-surface-elevated px-2 py-0.5 rounded-full">
                        via {recover.source}
                      </span>
                    )}
                    {recover.tool_calls?.length > 0 && (
                      <button
                        onClick={() => setShowRecoverTools(s => !s)}
                        className="flex items-center gap-1 text-xs text-text-dim hover:text-cbre-accent transition-colors"
                      >
                        <Wrench className="w-3 h-3" />
                        {recover.tool_calls.length} simulations
                        {showRecoverTools ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                      </button>
                    )}
                    <div className="ml-auto">
                      <FeedbackButtons
                        projectId={id} recType="recover"
                        voted={!!votes.recover}
                        onVote={(vote) => handleVote("recover", vote)}
                      />
                    </div>
                  </div>

                  {showRecoverTools && recover.tool_calls?.length > 0 && (
                    <div className="mb-3 space-y-1">
                      {recover.tool_calls.map((tc, i) => (
                        <div key={i} className="bg-surface-elevated border border-border-subtle rounded-lg px-3 py-2 text-xs">
                          <span className="font-mono text-cbre-accent font-medium">{tc.tool}</span>
                          <span className="text-text-dim ml-2">→</span>
                          <span className="text-text-secondary ml-2">{tc.result_summary}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Structured assessment */}
                  {recover.structured_assessment?.top_actions?.length > 0 && (
                    <div className="mb-4 bg-surface-elevated border border-border-subtle rounded-lg p-3">
                      <div className="flex items-center gap-2 mb-2">
                        <RiskBadge level={recover.structured_assessment.risk_tier} />
                        {recover.structured_assessment.estimated_recovery_cost && (
                          <span className="text-xs text-text-dim">
                            Recovery cost est. {fmt(recover.structured_assessment.estimated_recovery_cost)}
                          </span>
                        )}
                      </div>
                      {recover.structured_assessment.key_risk_driver && (
                        <p className="text-xs text-text-secondary mb-2 italic">
                          {recover.structured_assessment.key_risk_driver}
                        </p>
                      )}
                      <ol className="space-y-1.5">
                        {recover.structured_assessment.top_actions.map((a, i) => (
                          <li key={i} className="flex items-start gap-2 text-xs text-text-secondary">
                            <span className="shrink-0 w-4 h-4 rounded-full bg-cbre-accent text-cbre-green flex items-center justify-center text-[10px] font-bold mt-0.5">
                              {i + 1}
                            </span>
                            {a}
                          </li>
                        ))}
                      </ol>
                    </div>
                  )}

                  <Markdown>{recover.recommendation}</Markdown>
                </div>
              </div>
            )}
          </Card>
        </div>
      )}

      {/* Scenario Comparison Bars */}
      {scenarioData.length > 0 && (
        <div className="mb-6">
          <SectionTitle>Exposure Scenario Comparison</SectionTitle>
          <Card className="p-4">
            <div className="space-y-3">
              {scenarioData.map(s => {
                const maxVal = scenarioData[scenarioData.length - 1].value;
                const pct    = maxVal > 0 ? (s.value / maxVal) * 100 : 0;
                return (
                  <div key={s.name}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-text-secondary">{s.name}</span>
                      <span className="font-semibold text-text-primary">{fmt(s.value)}</span>
                    </div>
                    <div className="h-2 bg-surface-elevated rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-700"
                        style={{ width: `${pct}%`, background: s.color }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>
        </div>
      )}

      {/* Milestone Heatmap + DAG */}
      <SectionTitle>Milestone Dependency Graph</SectionTitle>
      <Card className="mb-6 overflow-hidden p-3" style={{ height: 295 }}>
        <MilestoneHeatmap nodes={nodes} />
        <div style={{ height: 230 }}>
          <ReactFlow
            nodes={rfNodes}
            edges={rfEdges}
            nodeTypes={nodeTypes}
            onNodeClick={onNodeClick}
            fitView
            fitViewOptions={{ padding: 0.2 }}
            proOptions={{ hideAttribution: true }}
          >
            <Background color="#1E3028" gap={16} />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      </Card>

      {selected && (
        <Card className="mb-6 p-4 border-l-4 border-cbre-accent">
          <p className="font-semibold text-text-primary mb-2">{selected.name}</p>
          <div className="grid grid-cols-4 gap-4 text-sm">
            <div>
              <span className="text-text-dim text-xs block">Status</span>
              <span className="text-text-secondary capitalize">{selected.status?.replace("_", " ")}</span>
            </div>
            <div>
              <span className="text-text-dim text-xs block">Delay</span>
              <span className="text-text-secondary">{selected.delay_days ? `+${selected.delay_days}d` : "On track"}</span>
            </div>
            <div>
              <span className="text-text-dim text-xs block">Risk Score</span>
              <span className="text-text-secondary">{(selected.delay_probability * 100).toFixed(0)}%</span>
            </div>
            <div>
              <span className="text-text-dim text-xs block">LD Sensitive</span>
              <span className="text-text-secondary">{selected.ld_sensitive ? "Yes" : "No"}</span>
            </div>
          </div>
        </Card>
      )}

      <div className="grid grid-cols-2 gap-6 mb-6">
        {/* Monte Carlo */}
        <div>
          <SectionTitle>Monte Carlo — Financial Exposure Distribution</SectionTitle>
          <Card className="p-4">
            {mcChart.length > 0 ? (
              <>
                <ResponsiveContainer width="100%" height={180}>
                  <AreaChart data={mcChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E3028" />
                    <XAxis dataKey="range" tick={{ fontSize: 10, fill: "#7B9E88" }} interval={3} />
                    <YAxis tick={{ fontSize: 10, fill: "#7B9E88" }} />
                    <Tooltip
                      contentStyle={{ background: "#112019", border: "1px solid #1E3028", borderRadius: 8 }}
                      labelStyle={{ color: "#E8F0EB" }}
                      formatter={(v) => [`${v} scenarios`, "Count"]}
                    />
                    <Area type="monotone" dataKey="count" stroke="#17E88F" fill="#17E88F" fillOpacity={0.15} />
                  </AreaChart>
                </ResponsiveContainer>
                <div className="flex gap-4 mt-3 text-xs text-center">
                  <div className="flex-1 bg-risk-low/10 rounded p-2">
                    <p className="text-text-dim">P10 (Best)</p>
                    <p className="font-bold text-risk-low">{fmt(monte_carlo.p10)}</p>
                  </div>
                  <div className="flex-1 bg-risk-medium/10 rounded p-2">
                    <p className="text-text-dim">P50 (Likely)</p>
                    <p className="font-bold text-risk-medium">{fmt(monte_carlo.p50)}</p>
                  </div>
                  <div className="flex-1 bg-risk-critical/10 rounded p-2">
                    <p className="text-text-dim">P90 (Worst)</p>
                    <p className="font-bold text-risk-critical">{fmt(monte_carlo.p90)}</p>
                  </div>
                </div>
              </>
            ) : <p className="text-sm text-text-dim p-4">No simulation data — no active delays</p>}
          </Card>
        </div>

        {/* Cascade Impact */}
        <div>
          <SectionTitle>Cascade Impact Chain</SectionTitle>
          <Card className="p-4 max-h-72 overflow-y-auto">
            {impact?.breakdown?.length > 0 ? (
              <div className="space-y-2">
                {impact.breakdown.map((b, i) => (
                  <div
                    key={i}
                    className={`flex items-center justify-between text-sm p-2 rounded-lg ${
                      b.ld_triggered ? "bg-risk-critical/10" : "bg-surface-elevated"
                    }`}
                  >
                    <div>
                      <p className="font-medium text-text-primary">{b.milestone}</p>
                      <p className="text-xs text-text-dim">{b.new_planned_date}</p>
                    </div>
                    <div className="text-right">
                      <p className={`font-semibold ${b.slip_days > 0 ? "text-risk-high" : "text-text-dim"}`}>
                        {b.slip_days > 0 ? `+${b.slip_days}d` : "—"}
                      </p>
                      {b.ld_triggered && <p className="text-xs text-risk-critical">{fmt(b.ld_amount)} LD</p>}
                    </div>
                  </div>
                ))}
              </div>
            ) : <p className="text-sm text-text-dim p-4">No cascade — project on track</p>}
          </Card>
        </div>
      </div>

    </div>
  );
}

function fmt(n) {
  if (!n && n !== 0) return "—";
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000)     return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}
