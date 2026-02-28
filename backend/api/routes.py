"""
FastAPI route handlers for the CI/CD Healing Agent API (PRD §7).

Endpoints:
    POST /run-agent       — kick off a new healing run
    GET  /status/{run_id} — poll current progress
    GET  /results/{run_id} — fetch completed results.json
"""

from __future__ import annotations

import asyncio
import json
import logging
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException

from backend.config import settings
from backend.langgraph.state import AgentState
from backend.langgraph.workflow import workflow
from backend.models.schemas import (
    NodeLog,
    NodeLogLevel,
    PipelinePhase,
    ResultsPayload,
    RunAgentRequest,
    RunAgentResponse,
    StatusResponse,
)
from backend.utils.results_writer import read_results

logger = logging.getLogger(__name__)
router = APIRouter()

# ── File-backed run tracker (survives uvicorn reloads) ────
_RUN_STORE_DIR = settings.BASE_DIR / "tmp" / "run_store"
_RUN_STORE_DIR.mkdir(parents=True, exist_ok=True)

# In-memory cache — lazily populated from disk
_run_cache: Dict[str, Dict[str, Any]] = {}


def _store_path(run_id: str) -> Path:
    return _RUN_STORE_DIR / f"{run_id}.json"


def _read_run(run_id: str) -> Optional[Dict[str, Any]]:
    """Read a run's status (cache-first, then disk)."""
    if run_id in _run_cache:
        return _run_cache[run_id]
    p = _store_path(run_id)
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        _run_cache[run_id] = data
        return data
    except Exception:
        return None


def _write_run(run_id: str, data: Dict[str, Any]) -> None:
    """Persist a run's status to cache + disk."""
    _run_cache[run_id] = data
    try:
        _store_path(run_id).write_text(
            json.dumps(data, default=str), encoding="utf-8"
        )
    except Exception as exc:
        logger.warning("Failed to persist run %s: %s", run_id, exc)


# ─────────────────────────────────────────────────────────────
# POST /run-agent
# ─────────────────────────────────────────────────────────────

@router.post("/run-agent", response_model=RunAgentResponse)
async def run_agent(request: RunAgentRequest, bg: BackgroundTasks):
    """
    Accept a GitHub repo URL + team info and start the autonomous
    healing pipeline in the background. Returns a run_id for polling.
    """
    run_id = str(uuid.uuid4())

    # Initialise tracking entry
    _write_run(run_id, {
        "phase": PipelinePhase.QUEUED.value,
        "iteration": 0,
        "message": "Run queued",
        "node_logs": [],
    })

    # Launch the LangGraph workflow as a background task
    bg.add_task(
        _execute_workflow,
        run_id=run_id,
        repo_url=request.repo_url,
        team_name=request.team_name,
        leader_name=request.leader_name,
    )

    logger.info("POST /run-agent: run_id=%s for %s", run_id, request.repo_url)
    return RunAgentResponse(run_id=run_id)


# ─────────────────────────────────────────────────────────────
# GET /status/{run_id}
# ─────────────────────────────────────────────────────────────

@router.get("/status/{run_id}", response_model=StatusResponse)
async def get_status(run_id: str):
    """Return the current phase / progress of a run with structured node logs."""
    entry = _read_run(run_id)
    if not entry:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    try:
        # Safely parse node logs — skip any that are malformed
        node_logs: List[NodeLog] = []
        for log_data in entry.get("node_logs", []):
            try:
                node_logs.append(NodeLog(**log_data))
            except Exception as log_err:
                logger.warning("Skipping malformed node log: %s", log_err)
        return StatusResponse(
            run_id=run_id,
            phase=entry.get("phase", "QUEUED"),
            iteration=entry.get("iteration", 0),
            message=entry.get("message", ""),
            node_logs=node_logs,
        )
    except Exception as exc:
        logger.error("Error building status response for %s: %s", run_id, exc)
        raise HTTPException(
            status_code=500,
            detail=f"Error reading status for run {run_id}: {exc}",
        )


# ─────────────────────────────────────────────────────────────
# GET /results/{run_id}
# ─────────────────────────────────────────────────────────────

@router.get("/results/{run_id}", response_model=ResultsPayload)
async def get_results(run_id: str):
    """Return the completed results.json for a run."""
    payload = read_results(run_id)
    if payload is None:
        raise HTTPException(
            status_code=404,
            detail="Results not ready or run not found",
        )
    return payload


# ─────────────────────────────────────────────────────────────
# Background workflow executor
# ─────────────────────────────────────────────────────────────

async def _execute_workflow(
    run_id: str,
    repo_url: str,
    team_name: str,
    leader_name: str,
) -> None:
    """
    Run the compiled LangGraph workflow in the background.
    Updates _run_store with progress so the /status endpoint
    can report real-time phase information.

    CRITICAL: This runs as a FastAPI BackgroundTask. If the uvicorn
    process restarts (e.g. file-watcher reload), this task is killed.
    Status is persisted to disk so the frontend can detect the stall.
    """
    initial_state: AgentState = {
        "run_id": run_id,
        "repo_url": repo_url,
        "team_name": team_name,
        "leader_name": leader_name,
        "iteration": 1,
        "max_retries": settings.MAX_RETRIES,
    }

    try:
        _update_status(run_id, PipelinePhase.CLONING, 0, "Cloning repository…")
        logger.info("[%s] Starting workflow for %s", run_id[:8], repo_url)

        # LangGraph's invoke is synchronous — run in a thread pool
        # so we don't block the event loop.
        result = await asyncio.to_thread(
            _run_sync_workflow, initial_state, run_id
        )

        # Check if the workflow itself reported an error in state
        if result.get("error"):
            error_msg = result["error"]
            logger.error("[%s] Workflow completed with error: %s", run_id[:8], error_msg)
            _update_status(
                run_id,
                PipelinePhase.ERROR,
                result.get("iteration", 1),
                f"Pipeline error: {error_msg}",
            )
        else:
            _update_status(
                run_id,
                PipelinePhase.COMPLETED,
                result.get("iteration", 1),
                "Pipeline complete",
            )
            logger.info("[%s] Workflow finished successfully", run_id[:8])

    except Exception as exc:
        tb = traceback.format_exc()
        logger.error(
            "[%s] Workflow CRASHED for %s:\n%s",
            run_id[:8], repo_url, tb,
        )
        # Persist error with full details so frontend can display it
        error_detail = f"{type(exc).__name__}: {exc}"
        _update_status(run_id, PipelinePhase.ERROR, 0, error_detail)

        # Also append an error log entry so it shows in the logs panel
        error_log = NodeLog(
            node="workflow",
            phase=PipelinePhase.ERROR,
            level=NodeLogLevel.ERROR,
            iteration=0,
            duration_ms=0,
            message="Workflow crashed",
            metrics={},
            timestamp=datetime.now(timezone.utc).isoformat(),
            error=error_detail,
        )
        _append_node_log(run_id, error_log)


def _run_sync_workflow(initial_state: AgentState, run_id: str) -> Dict[str, Any]:
    """
    Synchronous wrapper that invokes the LangGraph workflow
    and updates status after each node via the stream API.
    Captures structured logs with timing, metrics, and errors.
    """

    final_state: Dict[str, Any] = {}

    # Map node names to pipeline phases for status reporting
    _node_phase_map = {
        "repo_analyzer": PipelinePhase.CLONING,
        "test_runner": PipelinePhase.RUNNING_TESTS,
        "bug_classifier": PipelinePhase.CLASSIFYING,
        "fix_generator": PipelinePhase.GENERATING_FIX,
        "git_ops": PipelinePhase.COMMITTING,
        "ci_monitor": PipelinePhase.MONITORING_CI,
        "scoring": PipelinePhase.SCORING,
        "increment_iteration": PipelinePhase.RUNNING_TESTS,
    }

    # Each retry iteration traverses ~6 nodes; default recursion_limit=25
    # is too low for MAX_RETRIES=5.  Set a generous limit.
    config = {"recursion_limit": 100}

    for event in workflow.stream(initial_state, config=config):
        # event is a dict {node_name: node_output}
        for node_name, node_output in event.items():
            phase = _node_phase_map.get(node_name, PipelinePhase.CLONING)
            output = node_output if isinstance(node_output, dict) else {}

            iteration = output.get("iteration", final_state.get("iteration", 0))

            # Read timing injected by _timed_wrapper in workflow.py
            timing = output.pop("_node_timing", {})
            duration_ms = timing.get("duration_ms", 0)

            # Extract per-node metrics
            metrics = _extract_node_metrics(node_name, output, final_state)

            # Detect errors
            error_msg = output.get("error")
            level = NodeLogLevel.ERROR if error_msg else NodeLogLevel.INFO

            log_entry = NodeLog(
                node=node_name,
                phase=phase,
                level=level,
                iteration=iteration,
                duration_ms=duration_ms,
                message=f"Completed {node_name}" if not error_msg else f"{node_name} failed",
                metrics=metrics,
                timestamp=datetime.now(timezone.utc).isoformat(),
                error=error_msg,
            )

            _append_node_log(run_id, log_entry)
            _update_status(run_id, phase, iteration, f"Completed {node_name}")

            # ── Proactively advance to the NEXT phase ──────────
            # LangGraph stream emits events *after* a node completes,
            # so without this the UI would show the previous node's
            # phase during long-running nodes (e.g. ci_monitor).
            _next_phase_hint = {
                "repo_analyzer": (PipelinePhase.RUNNING_TESTS, "Running tests…"),
                "test_runner":   (PipelinePhase.CLASSIFYING, "Classifying bugs…"),
                "bug_classifier":(PipelinePhase.GENERATING_FIX, "Generating fixes…"),
                "fix_generator": (PipelinePhase.COMMITTING, "Committing fixes…"),
                "git_ops":       (PipelinePhase.MONITORING_CI, "Monitoring CI pipeline…"),
                "ci_monitor":    (PipelinePhase.SCORING, "Calculating score…"),
                "increment_iteration": (PipelinePhase.RUNNING_TESTS, "Retrying — running tests…"),
            }
            if node_name in _next_phase_hint:
                next_p, next_msg = _next_phase_hint[node_name]
                _update_status(run_id, next_p, iteration, next_msg)

            if isinstance(node_output, dict):
                final_state.update(node_output)

    return final_state


# ─────────────────────────────────────────────────────────────
# Node metrics extraction
# ─────────────────────────────────────────────────────────────

def _extract_node_metrics(
    node_name: str,
    output: Dict[str, Any],
    accumulated: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Pull domain-specific metrics from the node output.
    Returns a flat dict of key → value pairs suitable for JSON.
    """
    metrics: Dict[str, Any] = {}

    if node_name == "repo_analyzer":
        meta = output.get("repo_metadata", {})
        metrics["language"] = meta.get("language", "unknown")
        metrics["test_files"] = len(meta.get("test_files", []))
        metrics["source_files"] = len(meta.get("structure", []))

    elif node_name == "test_runner":
        failures = output.get("test_failures", [])
        metrics["tests_passed"] = output.get("tests_passed", False)
        metrics["failure_count"] = len(failures)
        if failures:
            metrics["first_failure"] = failures[0].get("test_name", "?")

    elif node_name == "bug_classifier":
        bugs = output.get("classified_bugs", [])
        metrics["classified_count"] = len(bugs)
        # Count by type
        type_counts: Dict[str, int] = {}
        for b in bugs:
            bt = b.get("bug_type", "UNKNOWN")
            type_counts[bt] = type_counts.get(bt, 0) + 1
        metrics["by_type"] = type_counts

    elif node_name == "fix_generator":
        patches = output.get("patches", [])
        metrics["patches_generated"] = len(patches)
        metrics["patches_applied"] = sum(1 for p in patches if p.get("applied"))

    elif node_name == "git_ops":
        metrics["branch"] = output.get("branch_name", "")
        shas = output.get("commit_shas", [])
        metrics["commits"] = len(shas)
        if shas:
            metrics["latest_sha"] = shas[-1][:8]

    elif node_name == "ci_monitor":
        metrics["ci_passed"] = output.get("ci_passed", False)
        runs = output.get("ci_runs", [])
        metrics["ci_runs_total"] = len(runs)

    elif node_name == "scoring":
        results = output.get("results", {})
        metrics["score"] = results.get("score", 0.0)
        metrics["final_status"] = results.get("final_status", "FAILED")
        metrics["fixes_applied"] = results.get("fixes_applied", 0)
        metrics["total_failures"] = results.get("total_failures", 0)

    elif node_name == "increment_iteration":
        metrics["new_iteration"] = output.get("iteration", 0)

    return metrics


# ─────────────────────────────────────────────────────────────
# Status + log helpers
# ─────────────────────────────────────────────────────────────

def _append_node_log(run_id: str, log: NodeLog) -> None:
    """Append a structured node log entry to the run store."""
    entry = _read_run(run_id)
    if entry is not None:
        entry.setdefault("node_logs", []).append(log.model_dump())
        _write_run(run_id, entry)
        logger.info(
            "[%s] node=%-20s phase=%-18s level=%-7s dur=%dms metrics=%s%s",
            run_id[:8],
            log.node,
            log.phase.value,
            log.level.value,
            log.duration_ms,
            log.metrics,
            f"  error={log.error}" if log.error else "",
        )


def _update_status(
    run_id: str,
    phase: PipelinePhase,
    iteration: int,
    message: str,
) -> None:
    """Update the run store entry (persisted to disk, survives reloads)."""
    entry = _read_run(run_id)
    if entry is None:
        entry = {
            "phase": phase.value if isinstance(phase, PipelinePhase) else phase,
            "iteration": iteration,
            "message": message,
            "node_logs": [],
        }
    else:
        entry["phase"] = phase.value if isinstance(phase, PipelinePhase) else phase
        entry["iteration"] = iteration
        entry["message"] = message
    _write_run(run_id, entry)
