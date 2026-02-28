import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useAgentStore } from "../store/useAgentStore";
import { useAutoScroll } from "../hooks/useAutoScroll";
import type { NodeLog } from "../types";

const LEVEL_COLORS: Record<string, string> = {
  INFO: "text-brand-400",
  WARNING: "text-yellow-400",
  ERROR: "text-red-400",
};

const LEVEL_BG: Record<string, string> = {
  INFO: "bg-brand-500/10 border-brand-500/20",
  WARNING: "bg-yellow-500/10 border-yellow-500/20",
  ERROR: "bg-red-500/10 border-red-500/20",
};

export default function LogsPanel() {
  const nodeLogs = useAgentStore((s) => s.nodeLogs);
  const isRunning = useAgentStore((s) => s.isRunning);
  const scrollRef = useAutoScroll(nodeLogs);
  const [expandedIdx, setExpandedIdx] = useState<number | null>(null);

  if (nodeLogs.length === 0 && !isRunning) return null;

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="panel"
    >
      <div className="panel-header mb-4">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">◆</span>
          <h3 className="section-title">AGENT LOGS</h3>
        </div>
        <div className="flex items-center gap-2">
          {isRunning && (
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
            </span>
          )}
          <span className="tag">{nodeLogs.length} ENTRIES</span>
        </div>
      </div>

      <div
        ref={scrollRef}
        className="max-h-[420px] overflow-y-auto space-y-2 pr-1 custom-scrollbar"
      >
        <AnimatePresence initial={false}>
          {nodeLogs.map((log, i) => (
            <LogEntry
              key={`${log.node}-${log.timestamp}-${i}`}
              log={log}
              expanded={expandedIdx === i}
              onToggle={() => setExpandedIdx(expandedIdx === i ? null : i)}
              index={i}
            />
          ))}
        </AnimatePresence>

        {isRunning && nodeLogs.length === 0 && (
          <p className="text-sm text-gray-500 animate-pulse py-4 text-center">
            Waiting for first agent log…
          </p>
        )}
      </div>
    </motion.section>
  );
}

function LogEntry({
  log,
  expanded,
  onToggle,
  index,
}: {
  log: NodeLog;
  expanded: boolean;
  onToggle: () => void;
  index: number;
}) {
  const levelColor = LEVEL_COLORS[log.level] ?? "text-gray-400";
  const levelBg = LEVEL_BG[log.level] ?? "bg-gray-800 border-gray-700";

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.02 }}
      className={`rounded-lg border cursor-pointer transition ${levelBg}`}
      onClick={onToggle}
    >
      {/* Header row */}
      <div className="flex items-center gap-3 px-4 py-2.5">
        <span className={`text-xs font-bold uppercase w-16 ${levelColor}`}>
          {log.level}
        </span>
        <span className="text-sm font-semibold text-white flex-1 truncate">
          {log.node}
        </span>
        <span className="text-xs text-gray-500 font-mono">
          {log.duration_ms}ms
        </span>
        <span className="text-xs text-gray-600 font-mono hidden sm:inline">
          iter {log.iteration}
        </span>
        <span className="text-[10px] text-gray-600 hidden lg:inline">
          {formatTs(log.timestamp)}
        </span>
        <span className="text-gray-500 text-xs">{expanded ? "▾" : "▸"}</span>
      </div>

      {/* Expanded detail */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-3 space-y-2 text-xs">
              {/* Message */}
              <div>
                <span className="text-gray-500">Message: </span>
                <span className="text-gray-300">{log.message}</span>
              </div>

              {/* Error */}
              {log.error && (
                <div className="bg-red-500/10 rounded px-3 py-2 font-mono text-red-400">
                  {log.error}
                </div>
              )}

              {/* Metrics */}
              {Object.keys(log.metrics).length > 0 && (
                <div>
                  <span className="text-gray-500 block mb-1">Metrics:</span>
                  <pre className="bg-gray-800 rounded p-2 font-mono text-gray-300 overflow-x-auto">
                    {JSON.stringify(log.metrics, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

function formatTs(ts: string): string {
  try {
    return new Date(ts).toLocaleTimeString();
  } catch {
    return ts;
  }
}
