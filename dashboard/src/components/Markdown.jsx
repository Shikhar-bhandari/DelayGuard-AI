import ReactMarkdown from "react-markdown";

export default function Markdown({ children, className = "" }) {
  if (!children) return null;
  return (
    <div className={`prose-dark ${className}`}>
      <ReactMarkdown
        components={{
          h1: ({ children }) => <h1 className="text-base font-bold text-text-primary mt-4 mb-2 first:mt-0">{children}</h1>,
          h2: ({ children }) => <h2 className="text-sm font-bold text-cbre-accent mt-4 mb-1.5 first:mt-0">{children}</h2>,
          h3: ({ children }) => <h3 className="text-sm font-semibold text-text-primary mt-3 mb-1 first:mt-0">{children}</h3>,
          p:  ({ children }) => <p className="text-sm text-text-secondary leading-relaxed mb-2 last:mb-0">{children}</p>,
          strong: ({ children }) => <strong className="font-semibold text-text-primary">{children}</strong>,
          em:     ({ children }) => <em className="italic text-text-dim">{children}</em>,
          ul: ({ children }) => <ul className="list-disc list-inside space-y-1 mb-2 text-sm text-text-secondary">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal list-inside space-y-1 mb-2 text-sm text-text-secondary">{children}</ol>,
          li: ({ children }) => <li className="leading-relaxed">{children}</li>,
          hr: () => <hr className="border-t border-border-subtle my-3" />,
          blockquote: ({ children }) => (
            <blockquote className="border-l-2 border-cbre-accent pl-3 my-2 text-sm text-text-dim italic">{children}</blockquote>
          ),
          code: ({ inline, children }) =>
            inline ? (
              <code className="bg-surface-elevated rounded px-1 py-0.5 text-xs font-mono text-cbre-accent">{children}</code>
            ) : (
              <pre className="bg-surface-elevated border border-border-subtle rounded-lg p-3 text-xs font-mono overflow-x-auto my-2">
                <code className="text-text-secondary">{children}</code>
              </pre>
            ),
          table: ({ children }) => (
            <div className="overflow-x-auto my-3">
              <table className="w-full text-xs border-collapse">{children}</table>
            </div>
          ),
          thead: ({ children }) => <thead className="bg-cbre-accent/10 text-cbre-accent">{children}</thead>,
          th:    ({ children }) => <th className="border border-border-subtle px-3 py-2 text-left font-semibold">{children}</th>,
          td:    ({ children }) => <td className="border border-border-subtle px-3 py-2 text-text-secondary">{children}</td>,
          tr:    ({ children }) => <tr className="even:bg-surface-elevated">{children}</tr>,
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}
