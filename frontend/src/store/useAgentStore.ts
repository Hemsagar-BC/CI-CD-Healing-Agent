import { create } from "zustand";
import type {
  PipelinePhase,
  NodeLog,
  ResultsPayload,
} from "../types";

/* ─── Store shape ───────────────────────────────── */

interface AgentState {
  // ── Run identity ──────────────────────
  runId: string | null;
  repoUrl: string;
  teamName: string;
  leaderName: string;

  // ── Execution state ───────────────────
  phase: PipelinePhase;
  iteration: number;
  message: string;
  nodeLogs: NodeLog[];
  isRunning: boolean;
  startedAt: number | null;

  // ── Results ───────────────────────────
  results: ResultsPayload | null;

  // ── Error state ───────────────────────
  error: string | null;

  // ── Actions ───────────────────────────
  setInputs: (repo: string, team: string, leader: string) => void;
  startRun: (runId: string) => void;
  updateStatus: (phase: PipelinePhase, iteration: number, message: string, logs: NodeLog[]) => void;
  setResults: (results: ResultsPayload) => void;
  setError: (error: string) => void;
  reset: () => void;
}

const initialState = {
  runId: null,
  repoUrl: "",
  teamName: "",
  leaderName: "",
  phase: "QUEUED" as PipelinePhase,
  iteration: 0,
  message: "",
  nodeLogs: [] as NodeLog[],
  isRunning: false,
  startedAt: null as number | null,
  results: null as ResultsPayload | null,
  error: null as string | null,
};

export const useAgentStore = create<AgentState>((set) => ({
  ...initialState,

  setInputs: (repo, team, leader) =>
    set({ repoUrl: repo, teamName: team, leaderName: leader }),

  startRun: (runId) =>
    set({
      runId,
      phase: "QUEUED",
      iteration: 0,
      message: "Run started…",
      nodeLogs: [],
      isRunning: true,
      startedAt: Date.now(),
      results: null,
      error: null,
    }),

  updateStatus: (phase, iteration, message, logs) =>
    set((state) => ({
      phase,
      iteration,
      message,
      nodeLogs: logs.length > 0 ? logs : state.nodeLogs,
      isRunning: phase !== "COMPLETED" && phase !== "ERROR",
    })),

  setResults: (results) =>
    set({ results, isRunning: false, phase: "COMPLETED" }),

  setError: (error) =>
    set({ error, isRunning: false, phase: "ERROR" }),

  reset: () => set(initialState),
}));
