import { Route, Routes } from "react-router-dom";

import Dashboard from "./components/Dashboard";
import JobDetail from "./components/JobDetail";

export default function App() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-ink-800">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-signal-success animate-pulse-dot" />
          <span className="font-display font-semibold text-ink-100 tracking-tight">
            scheduler
          </span>
          <span className="text-ink-600 text-sm">/</span>
          <span className="text-sm text-ink-400 font-mono">distributed job control</span>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/jobs/:id" element={<JobDetail />} />
        </Routes>
      </main>
    </div>
  );
}
