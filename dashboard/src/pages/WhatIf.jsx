import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getProject, postSimulate } from "../api/client";
import { Card, KpiCard, SectionTitle } from "../components/Card";
import { ArrowLeft, Play, Sliders } from "lucide-react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer,
} from "recharts";

export default function WhatIf() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [project, setProject]       = useState(null);
  const [milestones, setMilestones] = useState([]);
  const [selectedMs, setSelectedMs] = useState("");
  const [delay, setDelay]           = useState(7);
  const [result, setResult]         = useState(null);
  const [loading, setLoading]       = useState(false);

  useEffect(() => {
    getProject(id).then(d => {
      setProject(d.project);
      const active = d.nodes.filter(n => n.status !== "completed");
      setMilestones(active);
      if (active.length) setSelectedMs(active[0].id);
    });
  }, [id]);

  async function simulate() {
    if (!selectedMs) return;
    setLoading(true);
    try {
      const res = await postSimulate({ project_id: id, milestone_id: selectedMs, delay_days: delay });
      setResult(res);
    } finally {
      setLoading(false);
    }
  }

  if (!project) return (
    <div className="p-8 animate-pulse">
      <div className="h-8 bg-surface-elevated rounded w-64" />
    </div>
  );

  const cascadeRows = result
    ? Object.values(result.cascade).map(v => ({
        name: v.milestone_name.length > 18 ? v.milestone_name.slice(0, 16) + "…" : v.milestone_name,
        slip: v.cascaded_slip,
        ld:   v.financial_impact,
      }))
    : [];

  return (
    <div className="p-8">
      <button
        onClick={() => navigate(`/project/${id}`)}
        className="flex items-center gap-1 text-sm text-text-dim hover:text-cbre-accent mb-6 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> {project.name}
      </button>

      <div className="mb-8">
        <h1 className="text-2xl font-display font-semibold text-text-primary">What-If Simulator</h1>
        <p className="text-text-dim text-sm mt-1">
          Slide a delay onto any milestone and see the full financial cascade — before it happens.
        </p>
      </div>

      <div className="grid grid-cols-3 gap-8">
        {/* Controls */}
        <div className="col-span-1">
          <Card className="p-5 space-y-6">
            <div>
              <SectionTitle>Select Milestone</SectionTitle>
              <select
                value={selectedMs}
                onChange={e => setSelectedMs(e.target.value)}
                className="w-full bg-surface-elevated border border-border-subtle rounded-lg px-3 py-2 text-sm text-text-primary focus:outline-none focus:border-cbre-accent transition-colors"
              >
                {milestones.map(m => (
                  <option key={m.id} value={m.id}>{m.name}</option>
                ))}
              </select>
            </div>

            <div>
              <SectionTitle>Delay Duration — {Math.round(delay / 7)} weeks</SectionTitle>
              <input
                type="range" min={1} max={8} step={1}
                value={Math.round(delay / 7)}
                onChange={e => setDelay(parseInt(e.target.value) * 7)}
                className="w-full accent-cbre-accent"
              />
              <div className="flex justify-between text-xs text-text-dim mt-1">
                <span>1 week</span><span>4 weeks</span><span>8 weeks</span>
              </div>
              <p className="text-center text-2xl font-bold text-cbre-accent mt-2">+{delay} days</p>
            </div>

            <button
              onClick={simulate}
              disabled={loading || !selectedMs}
              className="w-full flex items-center justify-center gap-2 bg-cbre-accent text-cbre-green rounded-lg py-2.5 text-sm font-semibold hover:bg-cbre-accent/80 transition-colors disabled:opacity-50"
            >
              <Play className="w-4 h-4" />
              {loading ? "Simulating…" : "Run Simulation"}
            </button>

            {result && (
              <div className="space-y-2 pt-2 border-t border-border-subtle">
                <p className="text-xs text-text-dim uppercase tracking-wide">Result</p>
                {[
                  ["LD Penalty",      result.impact_fmt.ld_penalty],
                  ["Overhead",        result.impact_fmt.overhead_cost],
                  ["Revenue at Risk", result.impact_fmt.revenue_at_risk],
                ].map(([l, v]) => (
                  <div key={l} className="flex justify-between text-sm">
                    <span className="text-text-secondary">{l}</span>
                    <span className="font-medium text-text-primary">{v}</span>
                  </div>
                ))}
                <div className="flex justify-between text-sm pt-1 border-t border-border-subtle">
                  <span className="font-semibold text-text-primary">Total Exposure</span>
                  <span className="font-bold text-risk-critical">{result.impact_fmt.total_exposure}</span>
                </div>
              </div>
            )}
          </Card>
        </div>

        {/* Charts */}
        <div className="col-span-2 space-y-6">
          {result ? (
            <>
              {/* Monte Carlo */}
              <div>
                <SectionTitle>Monte Carlo — Exposure Confidence Bands</SectionTitle>
                <Card className="p-4">
                  <div className="grid grid-cols-3 gap-4 mb-4">
                    <div className="bg-risk-low/10 rounded-lg p-3 text-center">
                      <p className="text-xs text-text-dim">P10 Best case</p>
                      <p className="text-xl font-bold text-risk-low">{fmt(result.monte_carlo.p10)}</p>
                    </div>
                    <div className="bg-risk-medium/10 rounded-lg p-3 text-center">
                      <p className="text-xs text-text-dim">P50 Most likely</p>
                      <p className="text-xl font-bold text-risk-medium">{fmt(result.monte_carlo.p50)}</p>
                    </div>
                    <div className="bg-risk-critical/10 rounded-lg p-3 text-center">
                      <p className="text-xs text-text-dim">P90 Worst case</p>
                      <p className="text-xl font-bold text-risk-critical">{fmt(result.monte_carlo.p90)}</p>
                    </div>
                  </div>
                  <ResponsiveContainer width="100%" height={150}>
                    <BarChart data={result.monte_carlo.histogram?.map(b => ({
                      range: `$${(b.range_start / 1000).toFixed(0)}K`,
                      count: b.count,
                    }))}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E3028" />
                      <XAxis dataKey="range" tick={{ fontSize: 9, fill: "#7B9E88" }} interval={3} />
                      <YAxis tick={{ fontSize: 9, fill: "#7B9E88" }} />
                      <Tooltip
                        contentStyle={{ background: "#112019", border: "1px solid #1E3028", borderRadius: 8 }}
                        labelStyle={{ color: "#E8F0EB" }}
                      />
                      <Bar dataKey="count" fill="#17E88F" radius={[2, 2, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </Card>
              </div>

              {/* Cascade waterfall */}
              <div>
                <SectionTitle>Downstream Slip by Milestone</SectionTitle>
                <Card className="p-4">
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={cascadeRows} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E3028" />
                      <XAxis type="number" tick={{ fontSize: 10, fill: "#7B9E88" }} unit="d" />
                      <YAxis dataKey="name" type="category" tick={{ fontSize: 10, fill: "#7B9E88" }} width={120} />
                      <Tooltip
                        contentStyle={{ background: "#112019", border: "1px solid #1E3028", borderRadius: 8 }}
                        labelStyle={{ color: "#E8F0EB" }}
                        formatter={(v) => [`${v} days`, "Slip"]}
                      />
                      <Bar dataKey="slip" fill="#FF9800" radius={[0, 3, 3, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </Card>
              </div>
            </>
          ) : (
            <Card className="p-12 flex flex-col items-center justify-center text-center">
              <Sliders className="w-12 h-12 text-border-subtle mb-4" />
              <p className="text-text-secondary font-medium">Select a milestone and run the simulation</p>
              <p className="text-text-dim text-sm mt-1">The cascade and financial impact will appear here</p>
            </Card>
          )}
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
