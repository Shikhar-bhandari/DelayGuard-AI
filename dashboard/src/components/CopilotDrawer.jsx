import { useState } from "react";
import { useLocation } from "react-router-dom";
import { Bot, X } from "lucide-react";
import ChatPanel from "./ChatPanel";

export default function CopilotDrawer() {
  const [open, setOpen] = useState(false);
  const location = useLocation();

  const match = location.pathname.match(/^\/project\/([^/]+)/);
  const projectId = match ? match[1] : null;

  return (
    <>
      {/* Floating FAB */}
      {!open && (
        <button
          onClick={() => setOpen(true)}
          className="fixed bottom-6 right-6 z-50 flex items-center gap-2 bg-cbre-accent text-cbre-green font-semibold px-5 py-3 rounded-full shadow-xl hover:scale-105 transition-all duration-200"
        >
          <Bot className="w-4 h-4" />
          <span className="text-sm">Risk Copilot</span>
        </button>
      )}

      {/* Backdrop */}
      {open && (
        <div
          className="fixed inset-0 z-40 bg-black/50"
          onClick={() => setOpen(false)}
        />
      )}

      {/* Drawer */}
      <div
        style={{ backgroundColor: "#112019" }}
        className={`fixed top-0 right-0 z-50 h-full w-[420px] border-l border-border-subtle flex flex-col shadow-2xl transition-transform duration-300 ease-in-out ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-border-subtle shrink-0">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-full bg-cbre-accent/20 flex items-center justify-center">
              <Bot className="w-4 h-4 text-cbre-accent" />
            </div>
            <div>
              <p className="text-sm font-semibold text-text-primary">Risk Copilot</p>
              <p className="text-xs text-text-dim">
                {projectId ? "Project context loaded" : "Portfolio view"}
              </p>
            </div>
          </div>
          <button
            onClick={() => setOpen(false)}
            className="p-2 rounded-lg hover:bg-surface-elevated text-text-dim hover:text-text-primary transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Chat */}
        <div className="flex-1 overflow-hidden p-4 min-h-0">
          {open && <ChatPanel projectId={projectId} />}
        </div>
      </div>
    </>
  );
}
