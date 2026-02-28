import { motion } from "framer-motion";
import {
  RadialBarChart,
  RadialBar,
  PolarAngleAxis,
} from "recharts";
import { useAgentStore } from "../store/useAgentStore";

/**
 * ScorePanel — Premium radial gauge with score breakdown.
 */
export default function ScorePanel() {
  const results = useAgentStore((s) => s.results);
  if (!results) return null;

  const score = results.score;
  const data = [{ name: "Score", value: score, fill: scoreColor(score) }];

  const fixRatio =
    results.total_failures > 0
      ? results.fixes_applied / results.total_failures
      : 0;
  const baseScore = +(fixRatio * 60).toFixed(1);
  const ciBonus = results.final_status === "PASSED" ? 30 : 0;
  const iterPenalty = +Math.min(results.iterations * 2, 10).toFixed(1);

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="panel"
    >
      <div className="panel-header mb-4">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">◇</span>
          <h3 className="section-title">SCORE ANALYSIS</h3>
        </div>
        <span className="tag">METRICS</span>
      </div>

      <div className="flex flex-col md:flex-row items-center gap-6">
        {/* Radial gauge */}
        <div className="relative">
          <RadialBarChart
            width={170}
            height={170}
            cx={85}
            cy={85}
            innerRadius={55}
            outerRadius={75}
            barSize={14}
            data={data}
            startAngle={90}
            endAngle={-270}
          >
            <PolarAngleAxis
              type="number"
              domain={[0, 100]}
              angleAxisId={0}
              tick={false}
            />
            <RadialBar
              dataKey="value"
              cornerRadius={10}
              background={{ fill: "#1a1a2e" }}
            />
          </RadialBarChart>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-3xl font-black text-white font-mono">{score.toFixed(0)}</span>
            <span className="text-[10px] text-gray-500 uppercase tracking-widest">points</span>
          </div>
        </div>

        {/* Breakdown */}
        <div className="flex-1 w-full space-y-2.5 text-sm">
          <BreakdownRow label="Fix Ratio (60%)" value={`+${baseScore}`} positive />
          <BreakdownRow
            label="CI Pass Bonus (30%)"
            value={ciBonus > 0 ? `+${ciBonus}` : "0"}
            positive={ciBonus > 0}
          />
          <BreakdownRow label="Iteration Penalty" value={`−${iterPenalty}`} positive={false} />
          <div className="border-t border-gray-700/50 pt-2 flex justify-between items-center">
            <span className="text-[10px] font-bold uppercase tracking-widest text-gray-500">
              TOTAL SCORE
            </span>
            <span className="text-lg font-black font-mono text-white">{score.toFixed(1)}</span>
          </div>
        </div>
      </div>
    </motion.section>
  );
}

function BreakdownRow({
  label,
  value,
  positive,
}: {
  label: string;
  value: string;
  positive: boolean;
}) {
  return (
    <div className="flex justify-between items-center">
      <span className="text-gray-400 text-xs">{label}</span>
      <span className={`font-mono font-bold text-sm ${positive ? "text-emerald-400" : "text-red-400"}`}>
        {value}
      </span>
    </div>
  );
}

function scoreColor(score: number): string {
  if (score >= 80) return "#10b981";
  if (score >= 50) return "#f59e0b";
  return "#ef4444";
}
