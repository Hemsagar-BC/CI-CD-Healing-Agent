import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useAgentStore } from "../store/useAgentStore";
import type { NodeLog } from "../types";

/**
 * ReasoningPanel — WOW feature
 * Shows per-node reasoning: what the agent decided, confidence metrics,
 * and explanations extracted from the node logs.
 */
export default function ReasoningPanel() {
  const nodeLogs = useAgentStore((s) => s.nodeLogs);
  const [expandedIdx, setExpandedIdx] = useState<number | null>(null);

  // Filter logs that have meaningful metrics (reasoning data)
  const reasoningLogs = nodeLogs.filter(
    (l) => Object.keys(l.metrics).length > 0
  );

  if (reasoningLogs.length === 0) return null;

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="panel"
    >
      <div className="panel-header mb-4">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">◈</span>
          <h3 className="section-title">AGENT REASONING</h3>
        </div>
        <span className="tag">AI</span>
      </div>
      <p className="text-[10px] text-gray-600 mb-4 uppercase tracking-widest">
        Insight into what each agent decided and why.
      </p>

      <div className="space-y-2">
        {reasoningLogs.map((log, i) => (
          <ReasoningEntry
            key={`${log.node}-${i}`}
            log={log}
            expanded={expandedIdx === i}
            onToggle={() => setExpandedIdx(expandedIdx === i ? null : i)}
          />
        ))}
      </div>
    </motion.section>
  );
}

function ReasoningEntry({
  log,
  expanded,
  onToggle,
}: {
  log: NodeLog;
  expanded: boolean;
  onToggle: () => void;
}) {
  const confidence = deriveConfidence(log);

  return (
    <div
      className="border border-gray-800 rounded-lg overflow-hidden cursor-pointer
                 hover:border-gray-700 transition"
      onClick={onToggle}
    >
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3 bg-gray-800/30">
        <NodeIcon node={log.node} />
        <div className="flex-1">
          <span className="text-sm font-semibold text-white capitalize">
            {log.node.replace(/_/g, " ")}
          </span>
          <span className="text-xs text-gray-500 ml-2">
            Iteration {log.iteration}
          </span>
        </div>
        {confidence !== null && <ConfidenceBar value={confidence} />}
        <span className="text-gray-500 text-xs">{expanded ? "▾" : "▸"}</span>
      </div>

      {/* Detail */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden"
          >
            <div className="px-4 py-3 space-y-3 text-sm">
              {/* Explanation */}
              <div>
                <span className="text-gray-500 text-xs uppercase block mb-1">
                  Decision Summary
                </span>
                <p className="text-gray-300">{deriveExplanation(log)}</p>
              </div>

              {/* Metrics table */}
              <div>
                <span className="text-gray-500 text-xs uppercase block mb-1">
                  Metrics
                </span>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {Object.entries(log.metrics).map(([k, v]) => (
                    <div
                      key={k}
                      className="bg-gray-800 rounded-lg px-3 py-2"
                    >
                      <span className="text-[10px] text-gray-500 uppercase block">
                        {k.replace(/_/g, " ")}
                      </span>
                      <span className="text-sm font-semibold text-white">
                        {typeof v === "object" ? JSON.stringify(v) : String(v)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Error */}
              {log.error && (
                <div className="bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2 text-red-400 font-mono text-xs">
                  {log.error}
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/* ── Derived reasoning helpers ────────────────────── */

function deriveConfidence(log: NodeLog): number | null {
  const m = log.metrics;
  if (log.node === "bug_classifier") {
    const total = Number(m.classified_count ?? 0);
    return total > 0 ? Math.min(100, 60 + total * 5) : null;
  }
  if (log.node === "fix_generator") {
    const gen = Number(m.patches_generated ?? 0);
    const app = Number(m.patches_applied ?? 0);
    return gen > 0 ? Math.round((app / gen) * 100) : null;
  }
  if (log.node === "scoring") {
    return Number(m.score ?? 0);
  }
  return null;
}

function deriveExplanation(log: NodeLog): string {
  const m = log.metrics;

  switch (log.node) {
    case "repo_analyzer":
      return `Detected ${m.language ?? "unknown"} project with ${m.test_files ?? 0} test file(s) and ${m.source_files ?? 0} source file(s).`;
    case "test_runner":
      return m.tests_passed
        ? "All tests passed — no fixes needed."
        : `Found ${m.failure_count ?? 0} failing test(s). First failure: ${m.first_failure ?? "—"}`;
    case "bug_classifier":
      return `Classified ${m.classified_count ?? 0} bug(s). Types: ${JSON.stringify(m.by_type ?? {})}.`;
    case "fix_generator":
      return `Generated ${m.patches_generated ?? 0} patch(es), ${m.patches_applied ?? 0} applied successfully.`;
    case "git_ops":
      return `Pushed ${m.commits ?? 0} commit(s) to branch ${m.branch ?? "—"}.`;
    case "ci_monitor":
      return m.ci_passed
        ? "CI pipeline passed ✓"
        : "CI pipeline failed — may trigger retry.";
    case "scoring":
      return `Final score: ${m.score ?? 0}/100. Status: ${m.final_status ?? "—"}.`;
    default:
      return log.message || "No explanation available.";
  }
}

/* ── Small UI components ──────────────────────────── */

function NodeIcon({ node }: { node: string }) {
  const icons: Record<string, string> = {
    repo_analyzer: "📦",
    test_runner: "🧪",
    bug_classifier: "🔍",
    fix_generator: "🛠️",
    git_ops: "📝",
    ci_monitor: "📡",
    scoring: "🏆",
  };
  return <span className="text-lg">{icons[node] ?? "⚙️"}</span>;
}

function ConfidenceBar({ value }: { value: number }) {
  const color =
    value >= 80
      ? "bg-emerald-500"
      : value >= 50
        ? "bg-yellow-500"
        : "bg-red-500";
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 rounded-full bg-gray-700 overflow-hidden">
        <motion.div
          className={`h-full rounded-full ${color}`}
          initial={{ width: 0 }}
          animate={{ width: `${value}%` }}
          transition={{ duration: 0.6 }}
        />
      </div>
      <span className="text-[10px] text-gray-400 w-8 text-right font-mono">
        {value}%
      </span>
    </div>
  );
}
