import { useEffect, useRef, useState } from "react";

export function Card({ children, className = "" }) {
  return (
    <div className={`bg-surface-card rounded-xl border border-border-subtle ${className}`}>
      {children}
    </div>
  );
}

export function KpiCard({ label, value, sub, accent = false }) {
  const numericValue = typeof value === "number" ? value : parseFloat(String(value).replace(/[^0-9.]/g, ""));
  const isNumeric = !isNaN(numericValue) && typeof value === "number";
  const [displayed, setDisplayed] = useState(isNumeric ? 0 : value);
  const rafRef = useRef(null);

  useEffect(() => {
    if (!isNumeric) { setDisplayed(value); return; }
    const duration = 600;
    const start = performance.now();
    const animate = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplayed(Math.round(numericValue * eased));
      if (progress < 1) rafRef.current = requestAnimationFrame(animate);
    };
    rafRef.current = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(rafRef.current);
  }, [value]);

  return (
    <Card className="p-5">
      <p className="text-xs uppercase tracking-widest text-text-secondary mb-1">{label}</p>
      <p className={`text-2xl font-bold font-display ${accent ? "text-cbre-accent" : "text-text-primary"}`}>
        {displayed}
      </p>
      {sub && <p className="text-xs text-text-dim mt-0.5">{sub}</p>}
    </Card>
  );
}

export function SectionTitle({ children }) {
  return <h2 className="text-xs uppercase tracking-widest text-text-secondary mb-3">{children}</h2>;
}
