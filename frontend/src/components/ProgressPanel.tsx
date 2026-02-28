import { motion } from "framer-motion";
import { useAgentStore } from "../store/useAgentStore";
import { PIPELINE_PHASES } from "../types";
import type { PipelinePhase } from "../types";

function phaseIndex(phase: PipelinePhase): number {
  return PIPELINE_PHASES.findIndex((p) => p.key === phase);
}

export default function ProgressPanel() {
  const { phase, iteration, message, isRunning } = useAgentStore();
  const currentIdx = phaseIndex(phase);

  if (!isRunning && phase === "QUEUED") return null;

  const progress = Math.max(0, (currentIdx / (PIPELINE_PHASES.length - 1)) * 100);

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="panel"
    >
      <div className="panel-header mb-4">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">⟐</span>
          <h3 className="section-title">EXECUTION PROGRESS</h3>
        </div>
        <span className="tag">ITER {iteration}</span>
      </div>

      {/* Message */}
      <div className="flex items-center gap-2 mb-5">
        {isRunning && (
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500" />
          </span>
        )}
        <p className="text-sm text-gray-400 font-mono">{message}</p>
      </div>

      {/* Progress bar */}
      <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden mb-5">
        <motion.div
          className="h-full bg-gradient-to-r from-emerald-500 to-cyan-400 rounded-full"
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.5 }}
        />
      </div>

      {/* Phase stepper */}
      <div className="grid grid-cols-5 sm:grid-cols-10 gap-1">
        {PIPELINE_PHASES.map((p, i) => {
          const isDone = i < currentIdx;
          const isCurrent = i === currentIdx;

          return (
            <div key={p.key} className="flex flex-col items-center gap-1">
              <motion.div
                className={`w-8 h-8 rounded-lg flex items-center justify-center text-sm border transition-all
                  ${isDone ? "bg-emerald-500/20 border-emerald-500/40 text-emerald-400" : ""}
                  ${isCurrent ? "bg-cyan-500/20 border-cyan-400 text-cyan-300 shadow-lg shadow-cyan-500/20" : ""}
                  ${!isDone && !isCurrent ? "bg-gray-800/50 border-gray-700 text-gray-600" : ""}
                `}
                animate={isCurrent ? { scale: [1, 1.1, 1] } : {}}
                transition={isCurrent ? { duration: 1.5, repeat: Infinity } : {}}
              >
                {p.icon}
              </motion.div>
              <span className={`text-[8px] text-center leading-tight uppercase tracking-wider hidden sm:block
                ${isCurrent ? "text-cyan-400 font-bold" : "text-gray-600"}
              `}>
                {p.label}
              </span>
            </div>
          );
        })}
      </div>
    </motion.section>
  );
}
