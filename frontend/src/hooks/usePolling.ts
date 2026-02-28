import { useEffect, useRef } from "react";
import { useAgentStore } from "../store/useAgentStore";
import { fetchStatus, fetchResults } from "../services/api";

const POLL_INTERVAL = 3_000;          // 3s between successful polls
const POLL_BACKOFF_MAX = 10_000;      // max 10s between error retries
const MAX_CONSECUTIVE_ERRORS = 40;    // ~2-3 min of tolerance before giving up

/**
 * Poll GET /status/{runId} while a run is active.
 *
 * Error handling strategy:
 *   • On network/timeout errors: exponential backoff (3s → 6s → 10s cap).
 *   • After 40 consecutive errors (~2–3 minutes): show error to user.
 *   • On backend-reported ERROR phase: show error and stop polling.
 *   • On COMPLETED phase: fetch results and stop.
 */
export function usePolling() {
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const errorCountRef = useRef(0);

  const runId = useAgentStore((s) => s.runId);
  const isRunning = useAgentStore((s) => s.isRunning);
  const updateStatus = useAgentStore((s) => s.updateStatus);
  const setResults = useAgentStore((s) => s.setResults);
  const setError = useAgentStore((s) => s.setError);

  useEffect(() => {
    if (!runId || !isRunning) return;

    errorCountRef.current = 0;
    let cancelled = false;

    const schedule = (delay: number) => {
      if (cancelled) return;
      timerRef.current = setTimeout(poll, delay);
    };

    const getBackoffDelay = () => {
      const delay = POLL_INTERVAL * Math.pow(1.5, Math.min(errorCountRef.current, 5));
      return Math.min(delay, POLL_BACKOFF_MAX);
    };

    const poll = async () => {
      if (cancelled) return;

      try {
        const status = await fetchStatus(runId);
        errorCountRef.current = 0; // reset on success

        updateStatus(
          status.phase,
          status.iteration,
          status.message,
          status.node_logs ?? []
        );

        // Terminal states — fetch results and stop
        if (status.phase === "COMPLETED" || status.phase === "ERROR") {
          try {
            const results = await fetchResults(runId);
            setResults(results);
          } catch {
            if (status.phase === "ERROR") {
              setError(status.message || "Pipeline failed on backend");
            }
          }
          return; // stop polling — isRunning will be set to false by updateStatus
        }

        // Still running — schedule next poll
        schedule(POLL_INTERVAL);

      } catch (err: unknown) {
        errorCountRef.current += 1;

        const errMsg = err instanceof Error ? err.message : "Unknown error";
        const isTimeout = errMsg.includes("timeout");
        const isNetwork = errMsg.includes("Network Error") || errMsg.includes("ERR_NETWORK");

        // Log with context
        console.warn(
          `[Polling ${errorCountRef.current}/${MAX_CONSECUTIVE_ERRORS}] ` +
          `${isTimeout ? "Timeout" : isNetwork ? "Network" : "Error"}: ${errMsg}`
        );

        if (errorCountRef.current >= MAX_CONSECUTIVE_ERRORS) {
          const reason = isNetwork
            ? "Cannot reach backend server. Is it running on port 8000?"
            : isTimeout
            ? "Backend not responding (server may have restarted). Please try again."
            : `Connection lost: ${errMsg}`;
          setError(reason);
          return; // stop polling
        }

        // Retry with backoff
        schedule(getBackoffDelay());
      }
    };

    // Start polling immediately
    poll();

    return () => {
      cancelled = true;
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [runId, isRunning, updateStatus, setResults, setError]);
}
