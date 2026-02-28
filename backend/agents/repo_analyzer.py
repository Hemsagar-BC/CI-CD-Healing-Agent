"""
RepoAnalyzerAgent  (hardened)
─────────────────────────────
Clones the repository, parses its structure, identifies the programming
language, and discovers test files (PRD §5 — RepoAnalyzerAgent).

Hardening:
  • try/except around clone_repo with clear error propagation.
  • Returns "unknown" language instead of silently defaulting to python.
  • Caps _list_structure output to MAX_STRUCTURE_ENTRIES to avoid giant state.
  • Removes unused `repo` variable from clone.
  • _detect_language skips node_modules / __pycache__ / dist / build dirs.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List

from backend.config import settings
from backend.models.schemas import RepoMetadata
from backend.utils.git_utils import clone_repo

logger = logging.getLogger(__name__)

# Limit how many entries we store in structure (keep state small)
MAX_STRUCTURE_ENTRIES = 500

# Directories to skip when counting source files
_SKIP_DIRS = frozenset({
    "node_modules", "__pycache__", ".git", ".tox", ".mypy_cache",
    "dist", "build", "venv", ".venv", "env", ".env",
    "target", "bin", "obj", ".idea", ".vscode",
})

# Common test-file patterns per language
_TEST_PATTERNS: Dict[str, List[str]] = {
    "python": ["**/test_*.py", "**/*_test.py", "**/tests.py", "**/tests/**/*.py"],
    "javascript": ["**/*.test.js", "**/*.spec.js", "**/test/**/*.js", "**/__tests__/**/*.js"],
    "typescript": ["**/*.test.ts", "**/*.spec.ts", "**/test/**/*.ts", "**/__tests__/**/*.ts"],
    "java": ["**/Test*.java", "**/*Test.java", "**/*Tests.java"],
    "go": ["**/*_test.go"],
}

# Simple heuristic: map file extension → language
_EXT_TO_LANG = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".java": "java",
    ".go": "go",
}


def repo_analyzer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node — analyse the repository.

    Reads from state:
        repo_url, run_id

    Writes to state:
        repo_metadata  (RepoMetadata)
    """
    repo_url: str = state["repo_url"]
    run_id: str = state["run_id"]

    clone_path = settings.CLONE_DIR / run_id

    # ── Clone with error handling ──────────────────────
    try:
        clone_repo(repo_url, clone_path)
    except Exception as exc:
        logger.error(
            "RepoAnalyzer: failed to clone %s — %s", repo_url, exc,
        )
        raise RuntimeError(f"Clone failed for {repo_url}: {exc}") from exc

    # ── Detect dominant language ───────────────────────
    language = _detect_language(clone_path)

    # ── Find test files ────────────────────────────────
    test_files = _discover_tests(clone_path, language)

    # ── Capture a flat listing of the repo structure ───
    structure = _list_structure(clone_path, max_depth=3)

    metadata = RepoMetadata(
        repo_url=repo_url,
        clone_path=str(clone_path),
        language=language,
        test_files=test_files,
        structure=structure,
    )

    logger.info(
        "RepoAnalyzer: lang=%s, tests=%d, files=%d",
        language,
        len(test_files),
        len(structure),
    )

    return {"repo_metadata": metadata.model_dump()}


# ── Private helpers ────────────────────────────────────────

def _detect_language(root: Path) -> str:
    """Detect the dominant language by counting file extensions."""
    counts: Dict[str, int] = {}
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if _is_hidden(p) or _in_skip_dir(p, root):
            continue
        lang = _EXT_TO_LANG.get(p.suffix.lower())
        if lang:
            counts[lang] = counts.get(lang, 0) + 1
    if not counts:
        logger.warning(
            "RepoAnalyzer: no recognised source files — returning 'unknown'"
        )
        return "unknown"
    return max(counts, key=counts.get)  # type: ignore[arg-type]


def _discover_tests(root: Path, language: str) -> List[str]:
    """Find test files based on language-specific glob patterns."""
    patterns = _TEST_PATTERNS.get(language, _TEST_PATTERNS["python"])
    tests: List[str] = []
    seen = set()
    for pat in patterns:
        for match in root.glob(pat):
            if _is_hidden(match) or _in_skip_dir(match, root):
                continue
            rel = str(match.relative_to(root))
            if rel not in seen:
                seen.add(rel)
                tests.append(rel)
    return sorted(tests)


def _list_structure(root: Path, max_depth: int = 3) -> List[str]:
    """Return a flat list of relative paths up to max_depth, capped."""
    entries: List[str] = []
    for p in sorted(root.rglob("*")):
        if _is_hidden(p) or _in_skip_dir(p, root):
            continue
        rel = p.relative_to(root)
        if len(rel.parts) > max_depth:
            continue
        entries.append(str(rel))
        if len(entries) >= MAX_STRUCTURE_ENTRIES:
            logger.info(
                "RepoAnalyzer: structure capped at %d entries", MAX_STRUCTURE_ENTRIES,
            )
            break
    return entries


def _in_skip_dir(p: Path, root: Path) -> bool:
    """Return True if any component of the relative path is a skip directory."""
    try:
        rel = p.relative_to(root)
    except ValueError:
        return False
    return bool(_SKIP_DIRS & set(rel.parts))


def _is_hidden(p: Path) -> bool:
    """Check if any component of the path starts with '.' (e.g. .git)."""
    return any(part.startswith(".") for part in p.parts)
