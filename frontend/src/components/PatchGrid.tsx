import { motion } from "framer-motion";
import { useAgentStore } from "../store/useAgentStore";
import type { FixRecord } from "../types";

/**
 * PatchGrid — "PATCH DEPLOYMENT" section.
 * Shows each fix as a retro card in a responsive grid.
 */
export default function PatchGrid() {
  const results = useAgentStore((s) => s.results);
  if (!results || results.fixes.length === 0) return null;

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="panel"
    >
      {/* Header bar */}
      <div className="panel-header">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">⬡</span>
          <h3 className="section-title">PATCH DEPLOYMENT</h3>
        </div>
        <span className="tag">
          {results.fixes.filter((f) => f.status === "FIXED").length}/
          {results.fixes.length} APPLIED
        </span>
      </div>

      {/* Grid of patch cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 mt-4">
        {results.fixes.map((fix, i) => (
          <PatchCard key={`${fix.file}-${fix.line}-${i}`} fix={fix} i={i} />
        ))}
      </div>
    </motion.section>
  );
}

function PatchCard({ fix, i }: { fix: FixRecord; i: number }) {
  const isFixed = fix.status === "FIXED";

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ delay: i * 0.05 }}
      className={`patch-card ${isFixed ? "patch-card--fixed" : "patch-card--failed"}`}
    >
      {/* Top row: error label + line badge */}
      <div className="flex items-start justify-between gap-2 mb-2">
        <span className={`text-[11px] font-bold uppercase tracking-wider ${isFixed ? "text-emerald-400" : "text-red-400"}`}>
          {">"} {isFixed ? "FIXED" : "ERROR"}:
        </span>
        <span className="line-badge">L{fix.line}</span>
      </div>

      {/* Error description */}
      <p className="text-xs text-gray-300 font-mono leading-relaxed mb-3 line-clamp-2">
        {fix.commit_message}
      </p>

      {/* Bottom: fix applied tag */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          <span className={`w-1.5 h-1.5 rounded-full ${isFixed ? "bg-emerald-400" : "bg-red-400"}`} />
          <span className="text-[10px] font-bold uppercase tracking-widest text-gray-400">
            {isFixed ? "+ FIX APPLIED" : "✗ FIX FAILED"}
          </span>
        </div>
        <BugTag type={fix.bug_type} />
      </div>
    </motion.div>
  );
}

function BugTag({ type }: { type: string }) {
  return (
    <span className="bug-tag" data-type={type}>
      {type}
    </span>
  );
}
