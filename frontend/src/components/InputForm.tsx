import { useState } from "react";
import { motion } from "framer-motion";
import axios from "axios";
import { useAgentStore } from "../store/useAgentStore";
import { startAgent } from "../services/api";
import LoadingSpinner from "./LoadingSpinner";

/** Extract a human-readable message from any caught error. */
function extractErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    if (err.response?.data?.detail) return String(err.response.data.detail);
    if (err.code === "ECONNABORTED") return "Request timed out — the backend may be restarting. Please try again.";
    if (err.code === "ERR_NETWORK") return "Cannot reach the backend server. Is it running?";
    return err.message;
  }
  if (err instanceof Error) return err.message;
  return "Failed to start agent";
}

export default function InputForm() {
  const [repoUrl, setRepoUrl] = useState("");
  const [teamName, setTeamName] = useState("");
  const [leaderName, setLeaderName] = useState("");
  const [loading, setLoading] = useState(false);
  const [validationError, setValidationError] = useState("");

  const { startRun, setInputs, setError, isRunning } = useAgentStore();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setValidationError("");

    if (!repoUrl.trim() || !teamName.trim() || !leaderName.trim()) {
      setValidationError("All fields are required.");
      return;
    }

    if (!/^https:\/\/github\.com\/.+\/.+/.test(repoUrl.trim())) {
      setValidationError("Enter a valid GitHub HTTPS URL.");
      return;
    }

    setLoading(true);
    setInputs(repoUrl.trim(), teamName.trim(), leaderName.trim());

    // Retry up to 3 times with short delays for transient connection errors
    let lastError: unknown;
    for (let attempt = 1; attempt <= 3; attempt++) {
      try {
        const { run_id } = await startAgent({
          repo_url: repoUrl.trim(),
          team_name: teamName.trim(),
          leader_name: leaderName.trim(),
        });
        startRun(run_id);
        setLoading(false);
        return; // success
      } catch (err: unknown) {
        lastError = err;
        // Only retry on network / timeout errors (not 4xx/5xx)
        const isRetryable =
          axios.isAxiosError(err) &&
          (!err.response || err.code === "ECONNABORTED" || err.code === "ERR_NETWORK");
        if (!isRetryable || attempt === 3) break;
        // Wait before retrying (2s, 4s)
        await new Promise((r) => setTimeout(r, attempt * 2000));
      }
    }

    setError(extractErrorMessage(lastError));
    setLoading(false);
  };

  return (
    <motion.form
      onSubmit={handleSubmit}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="panel"
    >
      <div className="panel-header mb-5">
        <div className="flex items-center gap-3">
          <span className="text-emerald-400 text-lg">▶</span>
          <h2 className="section-title">INITIALIZE HEALING RUN</h2>
        </div>
        <span className="tag">INPUT</span>
      </div>

      <p className="text-xs text-gray-500 mb-5 uppercase tracking-wide">
        Enter the target GitHub repository and team credentials to begin autonomous CI/CD healing.
      </p>

      {/* Repo URL */}
      <div className="mb-4">
        <label className="input-label">GitHub Repository URL</label>
        <input
          type="url"
          placeholder="https://github.com/owner/repo"
          value={repoUrl}
          onChange={(e) => setRepoUrl(e.target.value)}
          disabled={loading || isRunning}
          className="input-field"
        />
      </div>

      {/* Team + Leader row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-5">
        <div>
          <label className="input-label">Team Name</label>
          <input
            type="text"
            placeholder="DevOps Alpha"
            value={teamName}
            onChange={(e) => setTeamName(e.target.value)}
            disabled={loading || isRunning}
            className="input-field"
          />
        </div>
        <div>
          <label className="input-label">Leader Name</label>
          <input
            type="text"
            placeholder="Jane Doe"
            value={leaderName}
            onChange={(e) => setLeaderName(e.target.value)}
            disabled={loading || isRunning}
            className="input-field"
          />
        </div>
      </div>

      {/* Validation error */}
      {validationError && (
        <p className="text-red-400 text-xs font-mono mb-4">⚠ {validationError}</p>
      )}

      {/* Submit */}
      <button
        type="submit"
        disabled={loading || isRunning}
        className="submit-btn"
      >
        {loading ? (
          <LoadingSpinner size={18} label="Initializing…" />
        ) : isRunning ? (
          <>
            <span className="inline-block w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            AGENT ACTIVE
          </>
        ) : (
          "▶ EXECUTE HEALING"
        )}
      </button>
    </motion.form>
  );
}
