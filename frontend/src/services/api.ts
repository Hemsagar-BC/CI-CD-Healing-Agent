import axios from "axios";
import type {
  RunAgentRequest,
  RunAgentResponse,
  StatusResponse,
  ResultsPayload,
} from "../types";

/* Timeout for the initial POST that triggers the pipeline.
   The backend should return a run_id almost instantly, but
   we allow extra time for slow cold-starts. */
const api = axios.create({
  baseURL: "/api",
  timeout: 30_000,
  headers: { "Content-Type": "application/json" },
});

/* Polling GETs hit a file-read endpoint and should respond in
   milliseconds. Use a moderate timeout so we detect server-down
   quickly and can apply backoff. */
const pollApi = axios.create({
  baseURL: "/api",
  timeout: 15_000,
  headers: { "Content-Type": "application/json" },
});

/* ── POST /run-agent ───────────────────────────── */

export async function startAgent(
  payload: RunAgentRequest
): Promise<RunAgentResponse> {
  const { data } = await api.post<RunAgentResponse>("/run-agent", payload);
  return data;
}

/* ── GET /status/{runId} ───────────────────────── */

export async function fetchStatus(runId: string): Promise<StatusResponse> {
  const { data } = await pollApi.get<StatusResponse>(`/status/${runId}`);
  return data;
}

/* ── GET /results/{runId} ──────────────────────── */

export async function fetchResults(runId: string): Promise<ResultsPayload> {
  const { data } = await pollApi.get<ResultsPayload>(`/results/${runId}`);
  return data;
}

export default api;
