import { motion } from "framer-motion";
import { useAgentStore } from "../store/useAgentStore";

export default function Timeline() {
  const results = useAgentStore((s) => s.results);

  if (!results || results.ci_runs.length === 0) return null;

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="panel"
    >
      <div className="panel-header mb-5">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">◉</span>
          <h3 className="section-title">CI/CD TIMELINE</h3>
        </div>
        <span className="tag">{results.ci_runs.length} RUNS</span>
      </div>

      <div className="relative pl-6">
        {/* Vertical connector */}
        <div className="absolute left-2.5 top-2 bottom-2 w-px bg-gray-800" />

        {results.ci_runs.map((run, i) => {
          const isPassed = run.status === "PASSED";
          const isLast = i === results.ci_runs.length - 1;

          return (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.1 }}
              className={`relative flex items-start gap-4 ${isLast ? "" : "mb-4"}`}
            >
              {/* Dot */}
              <div
                className={`absolute -left-3.5 top-2 w-2.5 h-2.5 rounded-full ring-4 ring-[#0d0d14]
                  ${isPassed ? "bg-emerald-500" : "bg-red-500"}`}
              />

              {/* Card */}
              <div className="flex-1 bg-gray-800/30 border border-gray-700/50 rounded-lg px-4 py-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white uppercase tracking-wider">
                    Iteration {run.iteration}
                  </span>
                  <span className={`text-[10px] font-bold uppercase tracking-widest ${isPassed ? "text-emerald-400" : "text-red-400"}`}>
                    {run.status}
                  </span>
                </div>
                <p className="text-[10px] text-gray-600 mt-1 font-mono">
                  {formatTimestamp(run.timestamp)}
                </p>
              </div>
            </motion.div>
          );
        })}
      </div>
    </motion.section>
  );
}

function formatTimestamp(ts: string): string {
  try {
    const d = new Date(ts);
    return d.toLocaleString();
  } catch {
    return ts;
  }
}
