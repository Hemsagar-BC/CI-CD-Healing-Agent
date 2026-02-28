"""
FixGeneratorAgent  (hardened)
─────────────────────────────
Uses an LLM to generate code patches for each classified bug,
applies the fix in-place, validates syntax, and rolls back on
broken output (PRD §5 — FixGeneratorAgent).

Hardening:
  • Deduplicates bugs that target the same file → one LLM call each.
  • Validates LLM output is non-empty and parses as valid syntax.
  • Rolls back to original code if the fix introduces a syntax error.
  • Guards against truncated / empty LLM responses.
  • Preserves full original_code in PatchResult (capped at 4 KB).
"""

from __future__ import annotations

import ast
import logging
from pathlib import Path
from typing import Any, Dict, List, Set

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from backend.config import settings
from backend.models.schemas import PatchResult

logger = logging.getLogger(__name__)

# Maximum characters kept in PatchResult.original_code / fixed_code
_CODE_CAP = 4_000

# Minimum character length to treat LLM output as non-trivially empty
_MIN_FIX_LENGTH = 10

# ── System prompt for the LLM fix generator ───────────────

_SYSTEM_PROMPT = """\
You are an expert software engineer. You are given a code file, a bug classification,
and an error message. Your job is to produce a MINIMAL, CORRECT fix.

Rules:
- Return ONLY the complete corrected file content — no explanations, no markdown fences.
- Preserve all existing functionality.
- Do NOT add unrelated changes.
- If you cannot confidently fix the bug, return the file unchanged.
"""


# ── Public LangGraph node ─────────────────────────────────

def fix_generator_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node — generate and apply fixes for classified bugs.

    Reads from state:
        classified_bugs, repo_metadata

    Writes to state:
        patches  (list of PatchResult dicts)
    """
    bugs: List[Dict[str, Any]] = state.get("classified_bugs", [])
    clone_path: str = state["repo_metadata"]["clone_path"]
    language: str = state.get("repo_metadata", {}).get("language", "python")

    if not bugs:
        logger.info("FixGenerator: no bugs to fix — skipping")
        return {"patches": []}

    llm = ChatGoogleGenerativeAI(
        model=settings.LLM_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        google_api_key=settings.GOOGLE_API_KEY,
    )

    # Deduplicate: group bugs by file so we only patch each file once
    file_bugs: Dict[str, List[Dict[str, Any]]] = {}
    for bug in bugs:
        file_bugs.setdefault(bug["file"], []).append(bug)

    patches: List[Dict[str, Any]] = []
    seen_files: Set[str] = set()

    for file_rel, file_bug_list in file_bugs.items():
        if file_rel in seen_files:
            continue
        seen_files.add(file_rel)

        file_abs = Path(clone_path) / file_rel

        if not file_abs.exists():
            logger.warning("FixGenerator: file not found — %s", file_abs)
            for bug in file_bug_list:
                patches.append(
                    _make_patch(file_rel, bug, "", "", "File not found", False)
                )
            continue

        original_code = file_abs.read_text(encoding="utf-8", errors="replace")

        # Combine all bugs for this file into one prompt
        bug_descriptions = "\n".join(
            f"  • [{b['bug_type']}] line {b.get('line', '?')}: {b['error_message']}"
            for b in file_bug_list
        )
        user_prompt = (
            f"File: {file_rel}\n"
            f"Bugs found ({len(file_bug_list)}):\n{bug_descriptions}\n\n"
            f"--- FILE CONTENT ---\n{original_code}\n--- END ---"
        )

        try:
            response = llm.invoke([
                SystemMessage(content=_SYSTEM_PROMPT),
                HumanMessage(content=user_prompt),
            ])

            raw_response = (response.content or "").strip()

            # Guard: empty / truncated response
            if len(raw_response) < _MIN_FIX_LENGTH:
                raise ValueError(
                    f"LLM returned trivially short response ({len(raw_response)} chars)"
                )

            fixed_code = _strip_fences(raw_response)

            # Validate syntax for Python files before applying
            if language == "python" and file_rel.endswith(".py"):
                _validate_python_syntax(fixed_code, file_rel)

            # Apply the fix to disk
            file_abs.write_text(fixed_code, encoding="utf-8")
            applied = True
            explanation = f"Fix applied by LLM ({len(file_bug_list)} bug(s))"
            logger.info(
                "FixGenerator: patched %s — %d bug(s)", file_rel, len(file_bug_list)
            )

        except SyntaxError as se:
            logger.warning(
                "FixGenerator: LLM fix for %s has syntax error (%s) — rolling back",
                file_rel, se,
            )
            # Roll back — rewrite original
            file_abs.write_text(original_code, encoding="utf-8")
            fixed_code = original_code
            applied = False
            explanation = f"Rollback: LLM fix introduced syntax error — {se}"

        except Exception as exc:
            logger.error("FixGenerator: LLM error for %s — %s", file_rel, exc)
            fixed_code = original_code
            applied = False
            explanation = f"LLM error: {exc}"

        # Emit one patch per bug (all share the same fixed_code)
        for bug in file_bug_list:
            patches.append(
                _make_patch(
                    file_rel, bug, original_code, fixed_code, explanation, applied
                )
            )

    applied_count = sum(1 for p in patches if p["applied"])
    logger.info(
        "FixGenerator: %d/%d patches applied across %d file(s)",
        applied_count, len(patches), len(seen_files),
    )

    return {"patches": patches}


# ── Private helpers ────────────────────────────────────────

def _make_patch(
    file_rel: str,
    bug: Dict[str, Any],
    original_code: str,
    fixed_code: str,
    explanation: str,
    applied: bool,
) -> Dict[str, Any]:
    """Build a PatchResult dict, capping code length to keep state small."""
    return PatchResult(
        file=file_rel,
        line=bug.get("line", 0),
        bug_type=bug["bug_type"],
        original_code=original_code[:_CODE_CAP],
        fixed_code=fixed_code[:_CODE_CAP],
        explanation=explanation,
        applied=applied,
    ).model_dump()


def _validate_python_syntax(code: str, filename: str) -> None:
    """
    Compile *code* to check for syntax errors.
    Raises SyntaxError if the code cannot be parsed.
    """
    ast.parse(code, filename=filename)


def _strip_fences(text: str) -> str:
    """Remove markdown code fences (```python ... ```) if present."""
    lines = text.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines)
