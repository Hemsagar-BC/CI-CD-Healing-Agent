import type { FixStatus, RunStatus } from "../types";

interface Props {
  status: FixStatus | RunStatus;
  size?: "sm" | "md";
}

const colorMap: Record<string, string> = {
  PASSED: "bg-emerald-500/20 text-emerald-400 ring-emerald-500/40",
  FIXED: "bg-emerald-500/20 text-emerald-400 ring-emerald-500/40",
  FAILED: "bg-red-500/20 text-red-400 ring-red-500/40",
};

const sizeMap = {
  sm: "text-xs px-2 py-0.5",
  md: "text-sm px-3 py-1",
};

export default function StatusBadge({ status, size = "sm" }: Props) {
  const color = colorMap[status] ?? "bg-gray-700 text-gray-300 ring-gray-600";
  return (
    <span
      className={`inline-flex items-center font-semibold rounded-full ring-1 ${color} ${sizeMap[size]}`}
    >
      {status}
    </span>
  );
}
