"""
ScoringAgent  (hardened)
────────────────────────
Computes a final score (0-100) and builds the results.json payload (PRD §5, §10).

Hardening:
  • Score is always clamped to [0, 100].
  • total_failures counts unique files with bugs (not raw patches list length).
  • fixes_applied counts unique files successfully patched.
  • efficiency_bonus uses a log-decay: max(0, 1 - log2(iterations)/5).
  • Safe against empty/missing state keys.
"""

from __future__ import annotations

import logging
import math
from typing import Any, Dict, List, Set

from backend.models.schemas import (
    CIRunRecord,
    FixRecord,
    FixStatus,
    ResultsPayload,
    RunStatus,
)
from backend.utils.results_writer import write_results

logger = logging.getLogger(__name__)


def scoring_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node — compute score and produce results.json.

    Reads from state:
        repo_metadata, branch_name, patches, ci_runs,
        iteration, ci_passed, run_id

    Writes to state:
        results  (ResultsPayload dict)
    """
    repo_url: str = state.get("repo_metadata", {}).get("repo_url", "unknown")
    branch_name: str = state.get("branch_name", "unknown")
    patches: List[Dict[str, Any]] = state.get("patches", [])
    ci_runs_raw: List[Dict[str, Any]] = state.get("ci_runs", [])
    iteration: int = state.get("iteration", 1)
    ci_passed: bool = state.get("ci_passed", False)
    run_id: str = state.get("run_id", "unknown")

    # Build fix records
    fixes: List[FixRecord] = []
    for p in patches:
        fixes.append(
            FixRecord(
                file=p.get("file", "unknown"),
                bug_type=p.get("bug_type", "UNKNOWN"),
                line=p.get("line", 0),
                commit_message=f"[AI-AGENT] Fix {p.get('bug_type', '?')} in {p.get('file', '?')}",
                status=FixStatus.FIXED if p.get("applied") else FixStatus.FAILED,
            )
        )

    # Build CI run records (guard against bad dicts)
    ci_runs: List[CIRunRecord] = []
    for cr in ci_runs_raw:
        try:
            ci_runs.append(CIRunRecord(**cr))
        except Exception as exc:
            logger.warning("Scoring: skipping malformed CI run record — %s", exc)

    # Count unique files, not raw patch count, to avoid double-counting
    failed_files: Set[str] = {p.get("file", "") for p in patches if p.get("file")}
    fixed_files: Set[str] = {
        p.get("file", "") for p in patches if p.get("applied") and p.get("file")
    }

    total_failures = len(failed_files)
    fixes_applied = len(fixed_files)
    final_status = RunStatus.PASSED if ci_passed else RunStatus.FAILED

    # Score formula: weighted combination, clamped to [0, 100]
    score = _compute_score(total_failures, fixes_applied, ci_passed, iteration)

    payload = ResultsPayload(
        repo_url=repo_url,
        branch_name=branch_name,
        total_failures=total_failures,
        fixes_applied=fixes_applied,
        final_status=final_status,
        iterations=iteration,
        score=round(score, 2),
        fixes=fixes,
        ci_runs=ci_runs,
    )

    # Persist to disk
    try:
        write_results(run_id, payload)
    except Exception as exc:
        logger.error("Scoring: failed to write results.json — %s", exc)

    logger.info(
        "Scoring: score=%.2f, status=%s, fixes=%d/%d (unique files), iterations=%d",
        score,
        final_status.value,
        fixes_applied,
        total_failures,
        iteration,
    )

    return {"results": payload.model_dump()}


# ── Scoring formula ────────────────────────────────────────

def _compute_score(
    total_failures: int,
    fixes_applied: int,
    ci_passed: bool,
    iterations: int,
) -> float:
    """
    Score = (fix_ratio × 60) + (ci_bonus × 30) + (efficiency_bonus × 10)

    - fix_ratio:        fixes_applied / total_failures (0–1)
    - ci_bonus:         1 if CI passed, else 0
    - efficiency_bonus: log-decay — max(0, 1 − log₂(iterations) / 5)
                        Iteration 1 → 1.0, Iteration 2 → 0.8, ...

    Final score is clamped to [0, 100].
    """
    if total_failures == 0:
        fix_ratio = 1.0 if ci_passed else 0.0
    else:
        fix_ratio = min(fixes_applied / total_failures, 1.0)

    ci_bonus = 1.0 if ci_passed else 0.0

    # Log-decay efficiency: gracefully penalises more retries
    efficiency_bonus = max(0.0, 1.0 - math.log2(max(iterations, 1)) / 5.0)

    raw = (fix_ratio * 60.0) + (ci_bonus * 30.0) + (efficiency_bonus * 10.0)

    # Clamp to [0, 100]
    return max(0.0, min(100.0, raw))
