import { useAgentStore } from "../store/useAgentStore";
import { usePolling } from "../hooks/usePolling";

import InputForm from "../components/InputForm";
import ProgressPanel from "../components/ProgressPanel";
import ScoreHero from "../components/ScoreHero";
import SummaryCard from "../components/SummaryCard";
import ScorePanel from "../components/ScorePanel";
import FixesTable from "../components/FixesTable";
import PatchGrid from "../components/PatchGrid";
import Timeline from "../components/Timeline";
import ReasoningPanel from "../components/ReasoningPanel";
import LogsPanel from "../components/LogsPanel";

export default function DashboardPage({ onBackToHome }: { onBackToHome: () => void }) {
  usePolling();

  const { runId, error, results, isRunning, reset } = useAgentStore();

  return (
    <div className="min-h-screen bg-[#0a0a0f]">
      {/* ── Header ──────────────────────────────────────── */}
      <header className="header-bar">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="header-logo">
              <span className="text-emerald-400 text-xl font-black">⬡</span>
            </div>
            <div>
              <h1 className="text-base font-black text-white tracking-wider uppercase">
                CI/CD Healing Agent
              </h1>
              <p className="text-[10px] text-gray-500 uppercase tracking-[0.25em]">
                Autonomous DevOps AI — Detect · Fix · Verify
              </p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button
              onClick={onBackToHome}
              className="group flex items-center gap-2 rounded-lg border border-gray-700/60 bg-[#0f0f1a] px-4 py-2 text-[10px] font-bold uppercase tracking-widest text-gray-400 font-mono hover:border-emerald-500/40 hover:text-emerald-400 hover:bg-emerald-500/[0.06] transition-all duration-300"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="group-hover:-translate-x-0.5 transition-transform duration-200">
                <path d="M19 12H5" />
                <path d="m12 19-7-7 7-7" />
              </svg>
              Home
            </button>
            {isRunning && (
              <div className="flex items-center gap-2">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
                </span>
                <span className="text-[10px] text-emerald-400 uppercase tracking-widest font-bold">
                  Active
                </span>
              </div>
            )}
            {runId && (
              <span className="tag hidden sm:inline-flex">
                {runId.slice(0, 8)}
              </span>
            )}
          </div>
        </div>
      </header>

      {/* ── Main ────────────────────────────────────────── */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
        {/* Error banner */}
        {error && (
          <div className="bg-red-500/10 border border-red-500/30 rounded-lg px-5 py-4 text-red-400 text-xs font-mono flex items-center justify-between">
            <span>
              <span className="font-bold text-red-300">⚠ ERROR:</span> {error}
            </span>
            <button
              onClick={reset}
              className="ml-4 px-3 py-1 rounded border border-red-500/40 text-red-300 hover:bg-red-500/20 transition text-[10px] uppercase tracking-wider font-bold shrink-0"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Input form — always visible */}
        <InputForm />

        {/* Progress — visible when running */}
        {(isRunning || (runId && !results)) && <ProgressPanel />}

        {/* Results sections */}
        {results && (
          <>
            {/* Score hero — full width cinematic score */}
            <ScoreHero />

            {/* Two-column: Run Intel + Score Analysis */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <SummaryCard />
              <ScorePanel />
            </div>

            {/* FIX DB table — full width */}
            <FixesTable />

            {/* PATCH DEPLOYMENT grid — full width */}
            <PatchGrid />

            {/* Two-column: Timeline + Reasoning */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Timeline />
              <ReasoningPanel />
            </div>
          </>
        )}

        {/* Logs panel */}
        {runId && <LogsPanel />}
      </main>

      {/* ── Footer ──────────────────────────────────────── */}
      <footer className="border-t border-gray-800/50 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 flex items-center justify-between">
          <span className="text-[10px] text-gray-600 uppercase tracking-widest">
            Autonomous CI/CD Healing Agent — LangGraph + React
          </span>
          <span className="text-[10px] text-gray-700 font-mono">v1.0</span>
        </div>
      </footer>
    </div>
  );
}
