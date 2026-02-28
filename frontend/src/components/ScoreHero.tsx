import { motion } from "framer-motion";
import { useAgentStore } from "../store/useAgentStore";

/**
 * ScoreHero — Big cinematic score display like the reference "25" panel.
 * Shows score, iteration matrix, and status at a glance.
 */
export default function ScoreHero() {
  const results = useAgentStore((s) => s.results);
  const startedAt = useAgentStore((s) => s.startedAt);
  if (!results) return null;

  const score = results.score;
  const isPassed = results.final_status === "PASSED";
  const elapsed = startedAt
    ? ((Date.now() - startedAt) / 1000).toFixed(0)
    : "—";

  return (
    <motion.section
      initial={{ opacity: 0, scale: 0.96 }}
      animate={{ opacity: 1, scale: 1 }}
      className="panel score-hero"
    >
      {/* Left: giant score */}
      <div className="flex flex-col sm:flex-row items-center gap-6 sm:gap-10">
        <div className="relative">
          {/* Glow ring */}
          <div className={`score-glow ${isPassed ? "score-glow--pass" : "score-glow--fail"}`} />
          <motion.span
            className="score-number"
            initial={{ scale: 0.5, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ type: "spring", stiffness: 150, damping: 12 }}
          >
            {score.toFixed(0)}
          </motion.span>
          <span className="score-max">/100</span>
        </div>

        {/* Right: metadata grid */}
        <div className="flex-1 w-full">
          {/* Top tag row */}
          <div className="flex items-center justify-between mb-4">
            <span className={`status-chip ${isPassed ? "status-chip--pass" : "status-chip--fail"}`}>
              {isPassed ? "✓ PIPELINE PASSED" : "✗ PIPELINE FAILED"}
            </span>
            <span className="tag">AI HEALING ENGINE</span>
          </div>

          {/* Iteration matrix */}
          <div className="panel-header mb-3">
            <h4 className="section-title text-sm">ITERATION MATRIX</h4>
            <span className="tag">{results.iterations} / 5 iterations</span>
          </div>

          {/* Stats row */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <StatBox label="FAILURES" value={results.total_failures} icon="🐛" />
            <StatBox label="FIXED" value={results.fixes_applied} icon="🔧" />
            <StatBox label="ITERATIONS" value={results.iterations} icon="🔄" />
            <StatBox label="TIME" value={`${elapsed}s`} icon="⏱️" />
          </div>

          {/* Branch info */}
          <div className="mt-3 flex items-center gap-2 text-xs">
            <span className="text-gray-500">BRANCH:</span>
            <span className="font-mono text-emerald-400 truncate">
              {results.branch_name || "—"}
            </span>
          </div>
        </div>
      </div>
    </motion.section>
  );
}

function StatBox({ label, value, icon }: { label: string; value: string | number; icon: string }) {
  return (
    <div className="stat-box">
      <span className="text-base">{icon}</span>
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  );
}
