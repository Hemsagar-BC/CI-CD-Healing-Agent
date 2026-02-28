import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useAgentStore } from "../store/useAgentStore";
import type { FixRecord } from "../types";

type SortKey = "file" | "bug_type" | "line" | "status";

/**
 * FixesTable — Premium "FIX DB" table matching the retro-futuristic reference.
 */
export default function FixesTable() {
  const results = useAgentStore((s) => s.results);
  const [sortKey, setSortKey] = useState<SortKey>("file");
  const [sortAsc, setSortAsc] = useState(true);

  if (!results || results.fixes.length === 0) return null;

  const sorted = [...results.fixes].sort((a, b) => {
    const dir = sortAsc ? 1 : -1;
    if (sortKey === "line") return (a.line - b.line) * dir;
    return String(a[sortKey]).localeCompare(String(b[sortKey])) * dir;
  });

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) setSortAsc(!sortAsc);
    else {
      setSortKey(key);
      setSortAsc(true);
    }
  };

  const headers: { key: SortKey; label: string; width?: string }[] = [
    { key: "file", label: "FILE", width: "w-[200px]" },
    { key: "bug_type", label: "BUG TYPE", width: "w-[140px]" },
    { key: "line", label: "LINE", width: "w-[80px]" },
    { key: "status", label: "STATUS", width: "w-[120px]" },
  ];

  const fixedCount = results.fixes.filter((f) => f.status === "FIXED").length;

  return (
    <motion.section
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="panel"
    >
      {/* Header */}
      <div className="panel-header mb-4">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">⚡</span>
          <h3 className="section-title">FIX DB</h3>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-gray-500 font-mono">
            {fixedCount}/{results.fixes.length} resolved
          </span>
          <span className="tag">LNK/01</span>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto custom-scrollbar">
        <table className="w-full text-sm text-left fix-table">
          <thead>
            <tr>
              {headers.map((h) => (
                <th
                  key={h.key}
                  onClick={() => toggleSort(h.key)}
                  className={`fix-table-th ${h.width || ""}`}
                >
                  {h.label}
                  {sortKey === h.key && (
                    <span className="ml-1 text-emerald-400">{sortAsc ? "↑" : "↓"}</span>
                  )}
                </th>
              ))}
              <th className="fix-table-th">COMMIT MESSAGE</th>
            </tr>
          </thead>
          <tbody>
            <AnimatePresence>
              {sorted.map((fix, i) => (
                <FixRow key={`${fix.file}-${fix.line}-${i}`} fix={fix} i={i} />
              ))}
            </AnimatePresence>
          </tbody>
        </table>
      </div>
    </motion.section>
  );
}

function FixRow({ fix, i }: { fix: FixRecord; i: number }) {
  const isFixed = fix.status === "FIXED";
  return (
    <motion.tr
      initial={{ opacity: 0, x: -8 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0 }}
      transition={{ delay: i * 0.03 }}
      className="fix-table-row"
    >
      <td className="fix-table-td font-mono text-cyan-400 break-all">
        {fix.file}
      </td>
      <td className="fix-table-td">
        <span className="bug-tag" data-type={fix.bug_type}>{fix.bug_type}</span>
      </td>
      <td className="fix-table-td font-mono text-gray-300">L{fix.line}</td>
      <td className="fix-table-td">
        {isFixed ? (
          <span className="inline-flex items-center gap-1.5 text-emerald-400 text-xs font-bold">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 inline-block" />
            ✓ Fixed
          </span>
        ) : (
          <span className="inline-flex items-center gap-1.5 text-red-400 text-xs font-bold">
            <span className="w-1.5 h-1.5 rounded-full bg-red-400 inline-block" />
            ✗ Failed
          </span>
        )}
      </td>
      <td className="fix-table-td text-gray-400 max-w-[280px] truncate">
        {fix.commit_message}
      </td>
    </motion.tr>
  );
}
