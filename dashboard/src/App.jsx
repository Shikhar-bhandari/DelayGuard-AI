import { BrowserRouter, Routes, Route } from "react-router-dom";
import { useState, useEffect } from "react";
import Sidebar       from "./components/Sidebar";
import Portfolio     from "./pages/Portfolio";
import ProjectDetail from "./pages/ProjectDetail";
import WhatIf        from "./pages/WhatIf";
import Alerts        from "./pages/Alerts";
import CopilotDrawer from "./components/CopilotDrawer";

export default function App() {
  const [aiActive, setAiActive] = useState(false);

  useEffect(() => {
    const onStart = () => setAiActive(true);
    const onEnd   = () => setAiActive(false);
    window.addEventListener("ai-start", onStart);
    window.addEventListener("ai-end",   onEnd);
    return () => {
      window.removeEventListener("ai-start", onStart);
      window.removeEventListener("ai-end",   onEnd);
    };
  }, []);

  return (
    <BrowserRouter>
      {/* AI Scanning Status Bar */}
      <div className="fixed top-0 left-0 right-0 z-[100] h-1 pointer-events-none">
        {aiActive && <div className="h-full ai-scan-bar" />}
      </div>

      <div className="flex min-h-screen bg-surface pt-1">
        <Sidebar />
        <main className="flex-1 overflow-y-auto">
          <Routes>
            <Route path="/"                   element={<Portfolio />} />
            <Route path="/project/:id"        element={<ProjectDetail />} />
            <Route path="/project/:id/whatif" element={<WhatIf />} />
            <Route path="/alerts"             element={<Alerts />} />
          </Routes>
        </main>
        <CopilotDrawer />
      </div>
    </BrowserRouter>
  );
}
