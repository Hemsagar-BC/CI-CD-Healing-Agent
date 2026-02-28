"""
TestRunnerAgent
───────────────
Executes tests inside a Docker sandbox, captures stdout/stderr logs,
and extracts structured failure information (PRD §5 — TestRunnerAgent).

Parsing strategy (pytest, --tb=short):
  1. Split output into per-test traceback sections (delimited by ___ lines).
  2. For each section, extract the source file, line, error type & message.
  3. Parse the FAILED summary lines for any tests not caught by step 1.
  4. Deduplicate by (file, test_name).
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Set, Tuple

from backend.models.schemas import TestFailure
from backend.sandbox.executor import sandbox

logger = logging.getLogger(__name__)

# ── Language → default test commands ──────────────────────

_DEFAULT_COMMANDS: Dict[str, str] = {
    "python": "python -m pytest -v --tb=short 2>&1",
    "javascript": "npm test 2>&1",
    "typescript": "npm test 2>&1",
    "java": "mvn test 2>&1",
    "go": "go test ./... -v 2>&1",
}


def test_runner_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node — run tests and extract failures.

    Reads from state:
        repo_metadata

    Writes to state:
        test_output   (raw logs)
        test_failures (list of TestFailure dicts)
        tests_passed  (bool)
    """
    meta = state["repo_metadata"]
    clone_path: str = meta["clone_path"]
    language: str = meta["language"]

    command = _DEFAULT_COMMANDS.get(language, _DEFAULT_COMMANDS["python"])

    logger.info("TestRunner: executing '%s' in sandbox", command)
    result = sandbox.run_tests(
        repo_path=clone_path,
        command=command,
        language=language,
    )

    stdout = result["stdout"]
    stderr = result["stderr"]
    exit_code = int(result["exit_code"])

    combined_output = f"{stdout}\n{stderr}".strip()
    tests_passed = exit_code == 0

    # Extract structured failures from logs
    failures: List[Dict[str, Any]] = []
    if not tests_passed:
        failures = _parse_failures(combined_output, language)

    logger.info(
        "TestRunner: exit_code=%d, passed=%s, failures=%d",
        exit_code,
        tests_passed,
        len(failures),
    )

    return {
        "test_output": combined_output,
        "test_failures": failures,
        "tests_passed": tests_passed,
    }


# ═══════════════════════════════════════════════════════════
# Failure parsers
# ═══════════════════════════════════════════════════════════

def _parse_failures(output: str, language: str) -> List[Dict[str, Any]]:
    """Delegate to a language-specific parser."""
    parsers = {
        "python": _parse_pytest_failures,
        "javascript": _parse_generic_failures,
        "typescript": _parse_generic_failures,
        "java": _parse_generic_failures,
        "go": _parse_go_failures,
    }
    parser = parsers.get(language, _parse_generic_failures)
    return parser(output)


# ── pytest parser ─────────────────────────────────────────

def _parse_pytest_failures(output: str) -> List[Dict[str, Any]]:
    """
    Parse pytest --tb=short output using three complementary strategies:

      1. Traceback sections:  ___ test_name ___ ... file:line: ErrorType
      2. FAILED summary line: FAILED path::test - ErrorType: msg
      3. Inline file:line errors (collection errors, import errors, etc.)

    Results are deduplicated by (file, test_name).
    """
    failures: List[Dict[str, Any]] = []
    seen: Set[Tuple[str, str]] = set()

    # ── Strategy 1: parse traceback sections ──────────
    # pytest wraps each failure in:
    #   _______ test_name _______
    #   <traceback lines>
    #   file.py:42: AssertionError
    sections = re.split(r"_{3,}\s+(.+?)\s+_{3,}", output)
    # sections = [pre, test_id_1, body_1, test_id_2, body_2, ...]
    for i in range(1, len(sections) - 1, 2):
        test_id = sections[i].strip()       # e.g. "test_add[1-2]" or "TestClass.test_x"
        body = sections[i + 1]

        # The last file:line in the section is typically the assertion site
        # Format: path/file.py:42: ErrorType   OR   path/file.py:42: in func_name
        tb_matches = re.findall(
            r"^([\w/\\.\-]+\.py):(\d+):\s*(.*)",
            body,
            re.MULTILINE,
        )

        # Extract the E-line error message:  E   AssertionError: expected 1, got 2
        error_lines = re.findall(r"^E\s+(.+)", body, re.MULTILINE)
        error_msg = " | ".join(line.strip() for line in error_lines) if error_lines else ""

        if tb_matches:
            # Use the LAST match — that's the assertion/error site
            src_file, src_line, inline_err = tb_matches[-1]
            if not error_msg:
                error_msg = inline_err.strip()

            key = (src_file, test_id)
            if key not in seen:
                seen.add(key)
                failures.append(
                    TestFailure(
                        file=src_file,
                        test_name=test_id,
                        line=int(src_line),
                        error_message=error_msg or "Test failed",
                        traceback=body.strip()[:2000],
                    ).model_dump()
                )

    # ── Strategy 2: FAILED summary lines ─────────────
    # FAILED tests/test_math.py::TestCalc::test_add - AssertionError: 1 != 2
    # FAILED tests/test_math.py::test_add[0] - assert 1 == 2
    for m in re.finditer(
        r"FAILED\s+([\w/\\.\-]+(?:::[\w\[\]\-\.]+)+)\s*[-–]\s*(.*)",
        output,
    ):
        full_id = m.group(1)        # tests/test_math.py::TestCalc::test_add
        error_msg_summary = m.group(2).strip()

        # Split into file and test identifier
        parts = full_id.split("::", 1)
        file_path = parts[0]
        test_name = parts[1] if len(parts) > 1 else "unknown"

        key = (file_path, test_name)
        if key not in seen:
            seen.add(key)
            line = _extract_line_number(output, file_path)
            failures.append(
                TestFailure(
                    file=file_path,
                    test_name=test_name,
                    line=line,
                    error_message=error_msg_summary or "Test failed",
                    traceback=_extract_section(output, test_name),
                ).model_dump()
            )

    # ── Strategy 3: inline file:line errors ──────────
    # Catches collection errors, SyntaxError, ImportError at module level
    # e.g. "ERROR tests/test_x.py" or "tests/test_x.py:5: SyntaxError: ..."
    if not failures:
        for m in re.finditer(
            r"([\w/\\.\-]+\.py):(\d+):\s*(\w*Error[^\n]*)",
            output,
        ):
            file_path = m.group(1)
            line_no = int(m.group(2))
            err = m.group(3).strip()
            key = (file_path, str(line_no))
            if key not in seen:
                seen.add(key)
                failures.append(
                    TestFailure(
                        file=file_path,
                        test_name="collection",
                        line=line_no,
                        error_message=err,
                    ).model_dump()
                )

    # ── Strategy 4: last-resort fallback ─────────────
    if not failures and _looks_like_failure(output):
        failures.append(
            TestFailure(
                file="unknown",
                test_name="unknown",
                line=0,
                error_message=_truncate(output, 500),
            ).model_dump()
        )

    return failures


# ── Go test parser ────────────────────────────────────────

def _parse_go_failures(output: str) -> List[Dict[str, Any]]:
    """Parse 'go test -v' output for FAIL entries."""
    failures: List[Dict[str, Any]] = []
    seen: Set[str] = set()

    # Pattern: file_test.go:42: error message
    for m in re.finditer(
        r"([\w/\\.\-]+_test\.go):(\d+):\s*(.*)",
        output,
    ):
        file_path = m.group(1)
        key = f"{file_path}:{m.group(2)}"
        if key not in seen:
            seen.add(key)
            failures.append(
                TestFailure(
                    file=file_path,
                    test_name="unknown",
                    line=int(m.group(2)),
                    error_message=m.group(3).strip(),
                ).model_dump()
            )

    # Fallback
    if not failures and _looks_like_failure(output):
        failures.append(
            TestFailure(
                file="unknown",
                test_name="unknown",
                line=0,
                error_message=_truncate(output, 500),
            ).model_dump()
        )

    return failures


# ── Generic parser ────────────────────────────────────────

def _parse_generic_failures(output: str) -> List[Dict[str, Any]]:
    """Generic failure parser for JS/TS/Java: look for file:line error lines."""
    failures: List[Dict[str, Any]] = []
    seen: Set[str] = set()

    for m in re.finditer(
        r"([\w/\\.\-]+):(\d+)(?::\d+)?\s*(.*(?:error|fail|exception).*)",
        output,
        re.IGNORECASE,
    ):
        key = f"{m.group(1)}:{m.group(2)}"
        if key not in seen:
            seen.add(key)
            failures.append(
                TestFailure(
                    file=m.group(1),
                    test_name="unknown",
                    line=int(m.group(2)),
                    error_message=m.group(3).strip(),
                ).model_dump()
            )

    if not failures and _looks_like_failure(output):
        failures.append(
            TestFailure(
                file="unknown",
                test_name="unknown",
                line=0,
                error_message=_truncate(output, 500),
            ).model_dump()
        )

    return failures


# ═══════════════════════════════════════════════════════════
# Shared helpers
# ═══════════════════════════════════════════════════════════

def _extract_line_number(output: str, file_path: str) -> int:
    """
    Find the *last* line number associated with a file in the output.
    The last occurrence is usually the assertion site, not an import.
    """
    escaped = re.escape(file_path)
    matches = re.findall(rf"{escaped}:(\d+)", output)
    return int(matches[-1]) if matches else 0


def _extract_section(output: str, test_name: str) -> str:
    """
    Extract the traceback section for a test from pytest output.
    Sections are delimited by rows of underscores:
        _______ test_name _______
        ... traceback ...
        _______ next_test _______   (or ====)
    """
    escaped = re.escape(test_name)
    pattern = rf"_{3,}\s+{escaped}\s+_{3,}\n(.*?)(?=\n_{3,}|\n={3,}|\Z)"
    m = re.search(pattern, output, re.DOTALL)
    return _truncate(m.group(1).strip(), 2000) if m else ""


def _looks_like_failure(text: str) -> bool:
    """Check if the output contains any error/failure indicators."""
    lower = text.lower()
    return any(kw in lower for kw in ("error", "fail", "exception", "traceback"))


def _truncate(text: str, limit: int) -> str:
    """Truncate text to limit chars, appending '…' if cut."""
    if len(text) <= limit:
        return text
    return text[:limit - 1] + "…"
