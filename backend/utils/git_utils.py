"""
Git helper utilities using GitPython and PyGithub.
Handles cloning, branch creation, committing, and pushing (PRD §4, §12).

Safety guarantees:
  • Branch names are validated against PRD §4 rules.
  • Pushes to main/master are blocked at multiple levels.
  • create_branch handles the case where the branch already exists.
  • commit_and_push skips empty commits gracefully.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import git
from github import Github

from backend.config import settings

logger = logging.getLogger(__name__)

# Branches we must never push to (PRD §12)
_PROTECTED_BRANCHES = frozenset({"main", "master", "develop", "release"})


# ═══════════════════════════════════════════════════════════
# Clone
# ═══════════════════════════════════════════════════════════

def clone_repo(repo_url: str, dest: str | Path) -> git.Repo:
    """Clone a GitHub repository to a local directory."""
    dest = Path(dest)
    if dest.exists():
        logger.info("Repo already cloned at %s — opening existing", dest)
        return git.Repo(str(dest))
    logger.info("Cloning %s → %s", repo_url, dest)
    auth_url = _inject_token(repo_url)
    return git.Repo.clone_from(auth_url, str(dest))


# ═══════════════════════════════════════════════════════════
# Branch
# ═══════════════════════════════════════════════════════════

def create_branch(repo: git.Repo, branch_name: str) -> str:
    """
    Create and checkout a new branch.  If the branch already exists
    locally, switch to it instead of crashing.

    Raises ValueError if branch_name is a protected branch.
    Returns the branch name.
    """
    _assert_not_protected(branch_name)

    existing = [ref.name for ref in repo.branches]
    if branch_name in existing:
        logger.info("Branch '%s' already exists — checking out", branch_name)
        repo.git.checkout(branch_name)
    else:
        logger.info("Creating branch: %s", branch_name)
        repo.git.checkout("-b", branch_name)
    return branch_name


# ═══════════════════════════════════════════════════════════
# Commit & Push
# ═══════════════════════════════════════════════════════════

def commit_and_push(
    repo: git.Repo,
    message: str,
    branch_name: str,
) -> str:
    """
    Stage all changes, commit with [AI-AGENT] prefix, and push to remote.

    Safety checks:
      • Refuses to push to protected branches (main, master, …).
      • Enforces [AI-AGENT] prefix on every commit message.
      • Skips gracefully if there are no staged changes.

    Returns the commit SHA, or an empty string if nothing was committed.
    """
    # ── Guard: never push to a protected branch ───────
    _assert_not_protected(branch_name)

    # ── Ensure [AI-AGENT] prefix (PRD §12) ────────────
    if not message.startswith("[AI-AGENT]"):
        message = f"[AI-AGENT] {message}"

    # ── Stage all changes ─────────────────────────────
    repo.git.add(A=True)

    # ── Guard: skip if working tree is clean ──────────
    if not repo.is_dirty(untracked_files=True) and not repo.index.diff("HEAD"):
        logger.info("No changes to commit — skipping")
        return ""

    repo.index.commit(message)

    origin = repo.remote("origin")
    origin.push(refspec=f"{branch_name}:{branch_name}")

    sha = repo.head.commit.hexsha
    logger.info("Committed %s on branch %s", sha[:8], branch_name)
    return sha


# ═══════════════════════════════════════════════════════════
# Branch naming  (PRD §4)
# ═══════════════════════════════════════════════════════════

def build_branch_name(team_name: str, leader_name: str) -> str:
    """
    Build a branch name following PRD §4 rules:
      1. Uppercase only.
      2. Replace spaces with underscores.
      3. No special characters except underscores.
      4. Must end with _AI_Fix.
      5. No leading/trailing/consecutive underscores.
      6. team_name and leader_name must each contribute
         at least one alphanumeric character.

    Raises ValueError if the inputs are empty / only special chars.
    """
    team_clean = _sanitise_part(team_name, label="team_name")
    leader_clean = _sanitise_part(leader_name, label="leader_name")

    branch = f"{team_clean}_{leader_clean}_AI_FIX"

    # Final validation — must match the expected format
    if not re.fullmatch(r"[A-Z0-9]+(?:_[A-Z0-9]+)*_AI_FIX", branch):
        raise ValueError(
            f"Generated branch name '{branch}' does not match the "
            f"required TEAM_LEADER_AI_FIX format."
        )

    return branch


# ═══════════════════════════════════════════════════════════
# GitHub API
# ═══════════════════════════════════════════════════════════

def get_github_repo(repo_url: str):
    """Return a PyGithub Repository object for API operations."""
    gh = Github(settings.GITHUB_TOKEN)
    match = re.search(r"github\.com[/:](.+?)/(.+?)(?:\.git)?$", repo_url)
    if not match:
        raise ValueError(f"Cannot parse GitHub owner/repo from URL: {repo_url}")
    owner, name = match.group(1), match.group(2)
    return gh.get_repo(f"{owner}/{name}")


# ═══════════════════════════════════════════════════════════
# Private helpers
# ═══════════════════════════════════════════════════════════

def _inject_token(url: str) -> str:
    """Inject GITHUB_TOKEN into HTTPS clone URL for authentication."""
    token = settings.GITHUB_TOKEN
    if token and url.startswith("https://"):
        return url.replace("https://", f"https://{token}@")
    return url


def _sanitise_part(value: str, label: str) -> str:
    """
    Sanitise a team or leader name into a clean uppercase token:
      • Strip whitespace, uppercase, replace spaces → underscores.
      • Remove all non-alphanumeric/underscore chars.
      • Collapse consecutive underscores.
      • Strip leading/trailing underscores.
      • Raise ValueError if the result is empty.
    """
    if not value or not value.strip():
        raise ValueError(
            f"{label} is empty. Provide a non-empty value to build the branch name."
        )

    cleaned = value.strip().upper()
    cleaned = cleaned.replace(" ", "_")
    cleaned = re.sub(r"[^A-Z0-9_]", "", cleaned)
    cleaned = re.sub(r"_+", "_", cleaned)
    cleaned = cleaned.strip("_")

    if not cleaned:
        raise ValueError(
            f"{label} ('{value}') contains no usable alphanumeric characters."
        )
    return cleaned


def _assert_not_protected(branch_name: str) -> None:
    """Raise ValueError if the branch is in the protected set."""
    if branch_name.lower() in _PROTECTED_BRANCHES:
        raise ValueError(
            f"Refusing to operate on protected branch '{branch_name}'. "
            f"PRD §12: Do not push directly to {', '.join(sorted(_PROTECTED_BRANCHES))}."
        )
