/* ─── Types mirroring backend Pydantic schemas ─── */

// ── Enums ─────────────────────────────────────────

export type BugType =
  | "LINTING"
  | "SYNTAX"
  | "LOGIC"
  | "TYPE_ERROR"
  | "IMPORT"
  | "INDENTATION";

export type FixStatus = "FIXED" | "FAILED";
export type RunStatus = "PASSED" | "FAILED";

export type PipelinePhase =
  | "QUEUED"
  | "CLONING"
  | "RUNNING_TESTS"
  | "CLASSIFYING"
  | "GENERATING_FIX"
  | "COMMITTING"
  | "MONITORING_CI"
  | "SCORING"
  | "COMPLETED"
  | "ERROR";

export type NodeLogLevel = "INFO" | "WARNING" | "ERROR";

// ── API request / response ────────────────────────

export interface RunAgentRequest {
  repo_url: string;
  team_name: string;
  leader_name: string;
}

export interface RunAgentResponse {
  run_id: string;
}

// ── Node-level structured log ─────────────────────

export interface NodeLog {
  node: string;
  phase: PipelinePhase;
  level: NodeLogLevel;
  iteration: number;
  duration_ms: number;
  message: string;
  metrics: Record<string, unknown>;
  timestamp: string;
  error: string | null;
}

// ── Status polling ────────────────────────────────

export interface StatusResponse {
  run_id: string;
  phase: PipelinePhase;
  iteration: number;
  message: string;
  node_logs: NodeLog[];
}

// ── results.json ──────────────────────────────────

export interface FixRecord {
  file: string;
  bug_type: string;
  line: number;
  commit_message: string;
  status: FixStatus;
}

export interface CIRunRecord {
  iteration: number;
  status: RunStatus;
  timestamp: string;
}

export interface ResultsPayload {
  repo_url: string;
  branch_name: string;
  total_failures: number;
  fixes_applied: number;
  final_status: RunStatus;
  iterations: number;
  score: number;
  fixes: FixRecord[];
  ci_runs: CIRunRecord[];
}

// ── Pipeline phase metadata (for stepper) ─────────

export interface PhaseInfo {
  key: PipelinePhase;
  label: string;
  icon: string;
}

export const PIPELINE_PHASES: PhaseInfo[] = [
  { key: "QUEUED", label: "Queued", icon: "⏳" },
  { key: "CLONING", label: "Cloning Repo", icon: "📦" },
  { key: "RUNNING_TESTS", label: "Running Tests", icon: "🧪" },
  { key: "CLASSIFYING", label: "Classifying Bugs", icon: "🔍" },
  { key: "GENERATING_FIX", label: "Generating Fixes", icon: "🛠️" },
  { key: "COMMITTING", label: "Committing", icon: "📝" },
  { key: "MONITORING_CI", label: "Monitoring CI", icon: "📡" },
  { key: "SCORING", label: "Scoring", icon: "🏆" },
  { key: "COMPLETED", label: "Completed", icon: "✅" },
  { key: "ERROR", label: "Error", icon: "❌" },
];
