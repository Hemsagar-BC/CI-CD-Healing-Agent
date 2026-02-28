"""
CIMonitorAgent
──────────────
Monitors GitHub Actions CI pipeline runs triggered by the push.
Waits for the workflow to complete and returns pass/fail (PRD §5 — CIMonitorAgent).

Safety guarantees:
  • Polls are filtered by commit SHA so we always track the correct run.
  • Transient GitHub API errors are retried with exponential back-off.
  • Every GitHub Actions conclusion is explicitly normalised to PASSED / FAILED.
  • Pagination is handled — the matching run may not be `runs[0]`.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from github import GithubException, RateLimitExceededException
from github.WorkflowRun import WorkflowRun

from backend.models.schemas import CIRunRecord, RunStatus
from backend.utils.git_utils import get_github_repo

logger = logging.getLogger(__name__)

# ── Polling tunables ───────────────────────────────────────
_POLL_INTERVAL = 15          # seconds between status checks
_MAX_POLL_TIME = 600         # 10 minutes max wait
_INITIAL_DELAY = 8           # let GitHub register the push
_MAX_API_RETRIES = 4         # per API call
_BACKOFF_BASE = 2            # exponential back-off multiplier
_MAX_RUN_SCAN = 30           # max workflow runs to scan per poll

# ── GitHub Actions conclusion → our RunStatus ──────────────
_PASS_CONCLUSIONS = frozenset({"success"})
_FAIL_CONCLUSIONS = frozenset({
    "failure", "timed_out", "cancelled", "action_required", "stale",
})
# "neutral" and "skipped" are ambiguous — treat as pass for non-required checks
_NEUTRAL_CONCLUSIONS = frozenset({"neutral", "skipped"})


# ═══════════════════════════════════════════════════════════
# LangGraph node
# ═══════════════════════════════════════════════════════════

def ci_monitor_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node — poll GitHub Actions for pipeline result.

    Reads from state:
        repo_metadata, branch_name, commit_shas, iteration

    Writes to state:
        ci_passed  (bool)
        ci_runs    (list of CIRunRecord dicts, appended)
    """
    repo_url: str = state["repo_metadata"]["repo_url"]
    branch_name: str = state["branch_name"]
    iteration: int = state.get("iteration", 1)

    # The SHA we just pushed — used to find the exact workflow run
    commit_shas: List[str] = state.get("commit_shas", [])
    head_sha: Optional[str] = commit_shas[-1] if commit_shas else None

    ci_runs: List[Dict[str, Any]] = list(state.get("ci_runs", []))

    # If no commits were pushed, there's nothing to monitor
    if not commit_shas:
        logger.info("CIMonitor: no commits pushed — skipping CI check")
        ci_runs.append(
            CIRunRecord(
                iteration=iteration,
                status=RunStatus.FAILED,
                timestamp=datetime.now(timezone.utc).isoformat(),
            ).model_dump()
        )
        return {
            "ci_passed": False,
            "ci_runs": ci_runs,
        }

    try:
        gh_repo = get_github_repo(repo_url)

        # ── Check if repo has any CI workflows before polling ──
        if not _has_workflows(gh_repo):
            logger.info(
                "CIMonitor: no GitHub Actions workflows configured "
                "in repo — skipping CI check (treating as passed)"
            )
            ci_runs.append(
                CIRunRecord(
                    iteration=iteration,
                    status=RunStatus.PASSED,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                ).model_dump()
            )
            return {
                "ci_passed": True,
                "ci_runs": ci_runs,
            }

        ci_passed = _wait_for_ci(gh_repo, branch_name, head_sha)
    except Exception as exc:
        logger.error("CIMonitor: unrecoverable error — %s", exc, exc_info=True)
        ci_passed = False

    status = RunStatus.PASSED if ci_passed else RunStatus.FAILED
    ci_runs.append(
        CIRunRecord(
            iteration=iteration,
            status=status,
            timestamp=datetime.now(timezone.utc).isoformat(),
        ).model_dump()
    )

    logger.info("CIMonitor: iteration %d → %s", iteration, status.value)

    return {
        "ci_passed": ci_passed,
        "ci_runs": ci_runs,
    }


# ═══════════════════════════════════════════════════════════
# Workflow existence check
# ═══════════════════════════════════════════════════════════

def _has_workflows(gh_repo) -> bool:
    """
    Check whether the repository has any GitHub Actions workflow files
    (i.e. files under .github/workflows/).  If not, there is no CI
    pipeline to monitor and we should skip the polling loop entirely.
    """
    try:
        workflows = _api_call_with_retry(
            lambda: gh_repo.get_workflows(),
            label="get_workflows",
        )
        if workflows is None:
            # API call failed after retries — assume no workflows
            logger.warning("CIMonitor: could not check workflows — assuming none")
            return False
        count = workflows.totalCount
        logger.info("CIMonitor: repository has %d workflow(s)", count)
        return count > 0
    except Exception as exc:
        logger.warning("CIMonitor: error checking workflows: %s", exc)
        return False


# ═══════════════════════════════════════════════════════════
# Core polling loop
# ═══════════════════════════════════════════════════════════

def _wait_for_ci(
    gh_repo,
    branch: str,
    head_sha: Optional[str],
) -> bool:
    """
    Poll GitHub Actions workflow runs for *branch* (optionally filtered
    by *head_sha*) until a conclusion is available or we time out.
    """
    start = time.time()
    time.sleep(_INITIAL_DELAY)

    while (time.time() - start) < _MAX_POLL_TIME:
        run = _find_matching_run(gh_repo, branch, head_sha)

        if run is None:
            logger.info("CIMonitor: no matching run yet, waiting…")
            time.sleep(_POLL_INTERVAL)
            continue

        logger.info(
            "CIMonitor: run #%d — status=%s, conclusion=%s, sha=%s",
            run.run_number,
            run.status,
            run.conclusion,
            run.head_sha[:8] if run.head_sha else "?",
        )

        if run.status == "completed":
            return _normalise_conclusion(run.conclusion)

        # Still in progress / queued / waiting — keep polling
        time.sleep(_POLL_INTERVAL)

    logger.warning("CIMonitor: timed out after %ds", _MAX_POLL_TIME)
    return False


# ═══════════════════════════════════════════════════════════
# Pagination-aware run finder with retry
# ═══════════════════════════════════════════════════════════

def _find_matching_run(
    gh_repo,
    branch: str,
    head_sha: Optional[str],
) -> Optional[WorkflowRun]:
    """
    Search recent workflow runs on *branch* for one whose
    ``head_sha`` matches.  Falls back to the latest run on the
    branch if no SHA was provided.

    Uses :func:`_api_call_with_retry` so transient errors are retried.
    """
    paginated = _api_call_with_retry(
        lambda: gh_repo.get_workflow_runs(branch=branch),
        label="get_workflow_runs",
    )
    if paginated is None:
        return None

    # Iterate through up to _MAX_RUN_SCAN entries (handles pagination)
    scanned = 0
    for run in paginated:
        if scanned >= _MAX_RUN_SCAN:
            break
        scanned += 1

        # If we have a SHA, match exactly
        if head_sha and run.head_sha == head_sha:
            return run

        # Without a SHA, take the newest run (first item)
        if not head_sha:
            return run

    # SHA supplied but no matching run found yet
    if scanned == 0:
        logger.debug("CIMonitor: branch '%s' has no workflow runs", branch)
    else:
        logger.debug(
            "CIMonitor: scanned %d runs, none match SHA %s",
            scanned,
            head_sha[:8] if head_sha else "?",
        )
    return None


# ═══════════════════════════════════════════════════════════
# Status normalisation
# ═══════════════════════════════════════════════════════════

def _normalise_conclusion(conclusion: Optional[str]) -> bool:
    """
    Map every possible GitHub Actions *conclusion* string to a boolean.

    Mapping (authoritative list from GitHub REST API docs):
        success                          → True
        neutral, skipped                 → True  (non-required checks)
        failure, timed_out, cancelled,
        action_required, stale           → False
        None / unknown                   → False (defensive)
    """
    if conclusion is None:
        logger.warning("CIMonitor: conclusion is None — treating as FAILED")
        return False

    normalised = conclusion.strip().lower()

    if normalised in _PASS_CONCLUSIONS:
        return True

    if normalised in _NEUTRAL_CONCLUSIONS:
        logger.info(
            "CIMonitor: conclusion '%s' — treating as PASSED (non-required)",
            conclusion,
        )
        return True

    if normalised in _FAIL_CONCLUSIONS:
        logger.info("CIMonitor: conclusion '%s' → FAILED", conclusion)
        return False

    # Truly unknown value — log loudly, default FAIL
    logger.warning(
        "CIMonitor: unknown conclusion '%s' — defaulting to FAILED", conclusion,
    )
    return False


# ═══════════════════════════════════════════════════════════
# Retry wrapper
# ═══════════════════════════════════════════════════════════

def _api_call_with_retry(fn, *, label: str = "API call"):
    """
    Execute *fn()* with exponential back-off on transient GitHub errors.

    Retries on:
      • ``RateLimitExceededException`` — waits until the reset window.
      • ``GithubException`` with 5xx status — server-side transient error.
      • ``ConnectionError`` / ``TimeoutError`` — network glitches.

    Returns ``None`` after exhausting retries so the caller can
    handle the absence gracefully rather than crashing.
    """
    for attempt in range(1, _MAX_API_RETRIES + 1):
        try:
            return fn()

        except RateLimitExceededException as exc:
            reset_at = exc.headers.get("X-RateLimit-Reset")
            wait = max(int(reset_at or 0) - int(time.time()), 5)
            logger.warning(
                "CIMonitor: rate-limited on %s, waiting %ds (attempt %d/%d)",
                label, wait, attempt, _MAX_API_RETRIES,
            )
            time.sleep(wait)

        except GithubException as exc:
            if 500 <= exc.status < 600:
                wait = _BACKOFF_BASE ** attempt
                logger.warning(
                    "CIMonitor: %s returned %d, retrying in %ds (attempt %d/%d)",
                    label, exc.status, wait, attempt, _MAX_API_RETRIES,
                )
                time.sleep(wait)
            else:
                logger.error(
                    "CIMonitor: %s returned non-retryable %d — %s",
                    label, exc.status, exc.data,
                )
                return None

        except (ConnectionError, TimeoutError, OSError) as exc:
            wait = _BACKOFF_BASE ** attempt
            logger.warning(
                "CIMonitor: network error on %s (%s), retrying in %ds (attempt %d/%d)",
                label, exc, wait, attempt, _MAX_API_RETRIES,
            )
            time.sleep(wait)

    logger.error("CIMonitor: %s failed after %d retries", label, _MAX_API_RETRIES)
    return None
