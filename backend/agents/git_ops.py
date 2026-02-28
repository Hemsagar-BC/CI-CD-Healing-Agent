"""
GitOpsAgent
───────────
Creates a branch (using strict naming rules), commits fixes with the
[AI-AGENT] prefix, and pushes to the remote (PRD §4, §5 — GitOpsAgent).

Safety guarantees:
  • Branch naming is validated via build_branch_name (raises on bad input).
  • create_branch is idempotent — safe on retry if branch already exists.
  • commit_and_push refuses to target main/master/protected branches.
  • Empty commits (no changed files) are skipped gracefully.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

import git as gitpython

from backend.utils.git_utils import (
    build_branch_name,
    commit_and_push,
    create_branch,
)

logger = logging.getLogger(__name__)


def git_ops_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node — branch, commit, and push fixes.

    Reads from state:
        repo_metadata, patches, team_name, leader_name, iteration

    Writes to state:
        branch_name, commit_shas
    """
    clone_path: str = state["repo_metadata"]["clone_path"]
    team_name: str = state["team_name"]
    leader_name: str = state["leader_name"]
    patches: List[Dict[str, Any]] = state.get("patches", [])
    iteration: int = state.get("iteration", 1)

    # Check if there are any applied patches before doing git ops
    applied_patches = [p for p in patches if p.get("applied")]
    if not applied_patches:
        logger.info("GitOps: no applied patches — skipping branch/commit")
        branch_name = build_branch_name(team_name, leader_name)
        return {
            "branch_name": branch_name,
            "commit_shas": state.get("commit_shas", []),
        }

    repo = gitpython.Repo(clone_path)

    # ── 1. Build & validate branch name (PRD §4) ─────
    # Raises ValueError on empty / invalid inputs.
    branch_name = build_branch_name(team_name, leader_name)

    # ── 2. Ensure we are on the correct branch ───────
    # create_branch is idempotent: creates if missing,
    # checks out if it already exists.
    if iteration == 1:
        # Start from the default branch so the new branch
        # forks from the latest HEAD.
        _checkout_default_branch(repo)

    # Safe for both first run and retries
    create_branch(repo, branch_name)

    # ── 3. Commit applied patches ────────────────────
    applied = [p for p in patches if p.get("applied")]
    if not applied:
        logger.info("GitOps: no patches to commit in iteration %d", iteration)
        return {
            "branch_name": branch_name,
            "commit_shas": state.get("commit_shas", []),
        }

    commit_msg = _build_commit_message(applied, iteration)

    # commit_and_push returns "" if there are no staged changes
    sha = commit_and_push(repo, commit_msg, branch_name)

    commit_shas: List[str] = list(state.get("commit_shas", []))
    if sha:
        commit_shas.append(sha)

    logger.info(
        "GitOps: committed %s on %s (iteration %d, %d fixes)",
        sha[:8] if sha else "(none)",
        branch_name,
        iteration,
        len(applied),
    )

    return {
        "branch_name": branch_name,
        "commit_shas": commit_shas,
    }


# ── Private helpers ────────────────────────────────────────

def _build_commit_message(applied: List[Dict[str, Any]], iteration: int) -> str:
    """Build a descriptive commit message with [AI-AGENT] prefix."""
    files = ", ".join(p["file"] for p in applied[:5])
    suffix = f" (+{len(applied) - 5} more)" if len(applied) > 5 else ""
    return (
        f"[AI-AGENT] Fix iteration {iteration}: "
        f"{len(applied)} patch(es) — {files}{suffix}"
    )


def _checkout_default_branch(repo: gitpython.Repo) -> None:
    """
    Switch to the repo's default branch (main or master)
    so the feature branch forks from the latest HEAD.
    Silently continues if checkout fails (e.g. detached HEAD).
    """
    for name in ("main", "master"):
        if name in [ref.name for ref in repo.branches]:
            try:
                repo.git.checkout(name)
                return
            except gitpython.GitCommandError:
                logger.debug("Could not checkout '%s', continuing", name)
    # If neither main nor master exists, stay on current branch
    logger.debug("No main/master branch found — staying on %s", repo.active_branch.name)
