import { NavLink } from "react-router-dom";
import { LayoutGrid, BellRing, GitBranch, AlertTriangle } from "lucide-react";
import { useEffect, useState } from "react";

const nav = [
  { to: "/",       icon: LayoutGrid, label: "Portfolio" },
  { to: "/alerts", icon: BellRing,   label: "Alerts"    },
];

export default function Sidebar() {
  const [criticalCount, setCriticalCount] = useState(0);

  useEffect(() => {
    try {
      const cached = localStorage.getItem("dg_portfolio");
      if (cached) {
        const projects = JSON.parse(cached);
        setCriticalCount(projects.filter(p => p.risk_level === "critical").length);
      }
    } catch {}
  }, []);

  return (
    <aside className="w-56 min-h-screen bg-surface border-r border-border-subtle flex flex-col shrink-0">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-border-subtle">
        <div className="flex items-center gap-2">
          <GitBranch className="text-cbre-accent w-5 h-5" />
          <div>
            <p className="text-text-primary text-sm font-semibold leading-tight">DelayGuard AI</p>
            <p className="text-text-dim text-xs">CBRE PJM Platform</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {nav.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors
               ${isActive
                 ? "bg-cbre-accent/10 text-cbre-accent font-medium border border-cbre-accent/20"
                 : "text-text-secondary hover:bg-surface-elevated hover:text-text-primary"
               }`
            }
          >
            <Icon className="w-4 h-4" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Risk pulse footer */}
      <div className="px-4 py-4 border-t border-border-subtle space-y-3">
        {criticalCount > 0 && (
          <div className="flex items-center gap-2 bg-risk-critical/10 border border-risk-critical/20 rounded-lg px-3 py-2">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-risk-critical opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-risk-critical" />
            </span>
            <span className="text-xs text-risk-critical font-medium">{criticalCount} critical</span>
            <AlertTriangle className="w-3 h-3 text-risk-critical ml-auto" />
          </div>
        )}
        <p className="text-text-dim text-xs">© 2025 CBRE Group, Inc.</p>
      </div>
    </aside>
  );
}
