import { motion } from "framer-motion";
import { useAgentStore } from "../store/useAgentStore";

/**
 * SummaryCard — Repo info and run details in premium panel.
 */
export default function SummaryCard() {
  const results = useAgentStore((s) => s.results);

  if (!results) return null;

  const isPassed = results.final_status === "PASSED";

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="panel"
    >
      <div className="panel-header mb-4">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">◈</span>
          <h3 className="section-title">RUN INTEL</h3>
        </div>
        <span className={`status-chip ${isPassed ? "status-chip--pass" : "status-chip--fail"}`}>
          {results.final_status}
        </span>
      </div>

      {/* Repo + branch details */}
      <div className="space-y-3 text-sm">
        <InfoRow label="REPOSITORY" mono>
          <a
            href={results.repo_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-cyan-400 hover:text-cyan-300 transition truncate"
          >
            {results.repo_url.replace("https://github.com/", "")}
          </a>
        </InfoRow>
        <InfoRow label="BRANCH" mono>
          <span className="text-emerald-400">{results.branch_name || "—"}</span>
        </InfoRow>
        <InfoRow label="FIX RATIO">
          <div className="flex items-center gap-3 flex-1">
            <div className="flex-1 h-2 bg-gray-800 rounded-full overflow-hidden">
              <motion.div
                className={`h-full rounded-full ${isPassed ? "bg-emerald-500" : "bg-amber-500"}`}
                initial={{ width: 0 }}
                animate={{
                  width: `${results.total_failures > 0 ? (results.fixes_applied / results.total_failures) * 100 : 0}%`,
                }}
                transition={{ duration: 1, delay: 0.3 }}
              />
            </div>
            <span className="text-white font-mono text-xs font-bold w-16 text-right">
              {results.fixes_applied}/{results.total_failures}
            </span>
          </div>
        </InfoRow>
        <InfoRow label="CI RUNS">
          <div className="flex items-center gap-1.5">
            {results.ci_runs.map((run, i) => (
              <span
                key={i}
                className={`w-3 h-3 rounded-sm ${run.status === "PASSED" ? "bg-emerald-500" : "bg-red-500"}`}
                title={`Iteration ${run.iteration}: ${run.status}`}
              />
            ))}
            {results.ci_runs.length === 0 && (
              <span className="text-gray-600 text-xs">No CI runs</span>
            )}
          </div>
        </InfoRow>
      </div>
    </motion.section>
  );
}

function InfoRow({
  label,
  children,
  mono,
}: {
  label: string;
  children: React.ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="flex items-center gap-4">
      <span className="text-[10px] font-bold uppercase tracking-widest text-gray-500 w-24 shrink-0">
        {label}
      </span>
      <div className={`flex-1 min-w-0 ${mono ? "font-mono" : ""}`}>{children}</div>
    </div>
  );
}
