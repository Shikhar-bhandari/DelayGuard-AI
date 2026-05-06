import { useState, useRef, useEffect } from "react";
import { agentChat } from "../api/client";
import Markdown from "./Markdown";
import { Send, Loader, ChevronDown, ChevronUp, Wrench } from "lucide-react";

export default function ChatPanel({ projectId }) {
  const [messages, setMessages]   = useState([]);
  const [input, setInput]         = useState("");
  const [loading, setLoading]     = useState(false);
  const [showTools, setShowTools] = useState({});
  const bottomRef                 = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function send() {
    const text = input.trim();
    if (!text || loading) return;
    const userMsg = { role: "user", content: text };
    const next    = [...messages, userMsg];
    setMessages(next);
    setInput("");
    setLoading(true);
    try {
      const res = await agentChat(projectId || "portfolio", next);
      setMessages(prev => [...prev, {
        role: "assistant", content: res.response,
        tool_calls: res.tool_calls ?? [], source: res.source,
      }]);
    } catch {
      setMessages(prev => [...prev, {
        role: "assistant",
        content: "Sorry, something went wrong. Check the backend is running.",
        tool_calls: [],
      }]);
    } finally {
      setLoading(false);
    }
  }

  const SUGGESTIONS = projectId ? [
    "What's the worst case if permits slip another 2 weeks?",
    "Which milestone is most dangerous to slip right now?",
    "Draft a client email about this delay.",
    "What's our total financial exposure?",
  ] : [
    "Which projects need my attention today?",
    "What's the total portfolio exposure?",
    "Which vendor is causing the most delays?",
    "Summarise the top 3 risks across all projects.",
  ];

  return (
    <div className="flex flex-col h-full">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-1 min-h-0">
        {messages.length === 0 && (
          <div className="pt-2">
            <p className="text-xs text-text-dim mb-3 uppercase tracking-wide">Try asking…</p>
            <div className="flex flex-wrap gap-2">
              {SUGGESTIONS.map(s => (
                <button
                  key={s}
                  onClick={() => setInput(s)}
                  className="text-xs bg-surface-elevated hover:bg-border-subtle border border-border-subtle hover:border-cbre-accent/40 text-text-secondary hover:text-cbre-accent rounded-full px-3 py-1.5 transition-all"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[90%] ${m.role === "user" ? "order-2" : ""}`}>
              {m.role === "assistant" && m.tool_calls?.length > 0 && (
                <div className="mb-1.5">
                  <button
                    onClick={() => setShowTools(s => ({ ...s, [i]: !s[i] }))}
                    className="flex items-center gap-1.5 text-xs text-text-dim hover:text-cbre-accent transition-colors"
                  >
                    <Wrench className="w-3 h-3" />
                    {m.tool_calls.length} tool call{m.tool_calls.length > 1 ? "s" : ""}
                    {showTools[i] ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                  </button>
                  {showTools[i] && (
                    <div className="mt-1 space-y-1">
                      {m.tool_calls.map((tc, j) => (
                        <div key={j} className="bg-surface-elevated border border-border-subtle rounded-lg px-3 py-2 text-xs">
                          <span className="font-mono text-cbre-accent font-medium">{tc.tool}</span>
                          <span className="text-text-dim ml-2">→</span>
                          <span className="text-text-secondary ml-2">{tc.result_summary}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                m.role === "user"
                  ? "bg-cbre-green text-white rounded-tr-sm whitespace-pre-wrap"
                  : "bg-surface-elevated border border-border-subtle text-text-primary rounded-tl-sm"
              }`}>
                {m.role === "user" ? m.content : <Markdown>{m.content}</Markdown>}
              </div>

              {m.role === "assistant" && m.source && (
                <p className="text-xs text-text-dim mt-1 px-1">via {m.source}</p>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-surface-elevated border border-border-subtle rounded-2xl rounded-tl-sm px-4 py-3 flex items-center gap-2">
              <Loader className="w-3.5 h-3.5 animate-spin text-cbre-accent" />
              <span className="text-sm text-text-secondary">Thinking…</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="mt-3 flex gap-2 border-t border-border-subtle pt-3">
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === "Enter" && !e.shiftKey && send()}
          placeholder="Ask anything about this project…"
          className="flex-1 bg-surface-elevated border border-border-subtle rounded-xl px-4 py-2.5 text-sm text-text-primary placeholder-text-dim focus:outline-none focus:border-cbre-accent transition-colors"
          disabled={loading}
        />
        <button
          onClick={send}
          disabled={loading || !input.trim()}
          className="bg-cbre-accent text-cbre-green rounded-xl px-4 py-2.5 hover:bg-cbre-accent/80 transition-colors disabled:opacity-40"
        >
          <Send className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
