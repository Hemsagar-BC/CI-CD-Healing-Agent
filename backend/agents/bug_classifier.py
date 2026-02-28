"""
BugClassifierAgent
──────────────────
Parses test logs and maps each error to a supported bug type:
LINTING, SYNTAX, LOGIC, TYPE_ERROR, IMPORT, INDENTATION (PRD §3, §5).

Classification strategy (deterministic, three-tier):
  1. **Exact error-type regex** — match the Python/JS/Java exception class name
     at word boundaries (highest confidence).
  2. **Contextual keyword regex** — match domain-specific phrases with word
     boundaries to avoid false positives (medium confidence).
  3. **LLM fallback** — if neither tier matches, ask the LLM for a classification
     constrained to the six allowed types (lowest confidence).
  4. **Default** — LOGIC if even the LLM can't decide.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from backend.models.schemas import BugType, ClassifiedBug

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════
# Tier 1 — Exact error-type regex rules  (highest confidence)
# ═══════════════════════════════════════════════════════════
# Each pattern is compiled with IGNORECASE and tested against the
# error message FIRST, then the traceback.  First match wins.

_TIER1_RULES: List[Tuple[BugType, re.Pattern]] = [
    # ── INDENTATION (must be before SYNTAX — it's a SyntaxError subclass) ──
    (BugType.INDENTATION, re.compile(
        r"\b(?:IndentationError|TabError|unexpected\s+indent|unindent)\b",
        re.IGNORECASE,
    )),

    # ── SYNTAX ─────────────────────────────────────────────
    (BugType.SYNTAX, re.compile(
        r"\b(?:SyntaxError|SyntaxWarning|ParseError"
        r"|unexpected\s+token|unexpected\s+EOF"
        r"|parsing\s+error|invalid\s+syntax)\b",
        re.IGNORECASE,
    )),

    # ── IMPORT ─────────────────────────────────────────────
    (BugType.IMPORT, re.compile(
        r"\b(?:ImportError|ModuleNotFoundError"
        r"|cannot\s+find\s+module"
        r"|No\s+module\s+named"
        r"|ModuleNotFoundError"
        r"|Cannot\s+resolve\s+module"
        r"|unable\s+to\s+resolve\s+dependency)\b",
        re.IGNORECASE,
    )),

    # ── TYPE_ERROR ─────────────────────────────────────────
    (BugType.TYPE_ERROR, re.compile(
        r"\b(?:TypeError|is\s+not\s+a\s+function"
        r"|undefined\s+is\s+not"
        r"|null\s+is\s+not"
        r"|incompatible\s+types"
        r"|cannot\s+be\s+cast\s+to"
        r"|ClassCastException"
        r"|type\s+mismatch)\b",
        re.IGNORECASE,
    )),

    # ── LINTING ────────────────────────────────────────────
    (BugType.LINTING, re.compile(
        r"\b(?:flake8|pylint|eslint|stylelint|mypy"
        r"|pep8|pycodestyle|ruff"
        r"|linting\s+error|lint\s+error"
        r"|code\s+style\s+violation"
        r"|convention\s+violation)\b",
        re.IGNORECASE,
    )),

    # ── LOGIC (explicit assertion failures) ────────────────
    (BugType.LOGIC, re.compile(
        r"\b(?:AssertionError|AssertionFailedError|AssertError"
        r"|AssertionError|assert\s+failed"
        r"|java\.lang\.AssertionError)\b",
        re.IGNORECASE,
    )),
]


# ═══════════════════════════════════════════════════════════
# Tier 2 — Contextual keyword regex rules  (medium confidence)
# ═══════════════════════════════════════════════════════════
# Broader patterns checked only if Tier 1 found nothing.
# Word boundaries prevent matching inside unrelated words.

_TIER2_RULES: List[Tuple[BugType, re.Pattern]] = [
    (BugType.INDENTATION, re.compile(
        r"\b(?:mixed\s+tabs\s+and\s+spaces|bad\s+indentation|wrong\s+indent)\b",
        re.IGNORECASE,
    )),

    (BugType.SYNTAX, re.compile(
        r"\b(?:unterminated\s+string|unexpected\s+end\s+of\s+input"
        r"|missing\s+[;:,\)\}]|expected\s+[;:,\)\}])\b",
        re.IGNORECASE,
    )),

    (BugType.IMPORT, re.compile(
        r"\b(?:require\s*\(\s*['\"]|could\s+not\s+resolve"
        r"|unresolved\s+import|package\s+not\s+found)\b",
        re.IGNORECASE,
    )),

    (BugType.TYPE_ERROR, re.compile(
        r"\b(?:NoneType|attribute\s+error|has\s+no\s+attribute"
        r"|AttributeError|not\s+callable"
        r"|expected\s+type|wrong\s+type)\b",
        re.IGNORECASE,
    )),

    (BugType.LINTING, re.compile(
        r"\b(?:code\s+smell|style\s+warning|formatting\s+error"
        r"|whitespace\s+error|trailing\s+whitespace)\b",
        re.IGNORECASE,
    )),

    (BugType.LOGIC, re.compile(
        r"\b(?:expected\s+.{1,60}\s+but\s+(?:got|was|received)"
        r"|!=\s*|not\s+equal"
        r"|should\s+(?:be|equal|return|have)"
        r"|mismatch|wrong\s+(?:result|value|output))\b",
        re.IGNORECASE,
    )),
]


# ═══════════════════════════════════════════════════════════
# Tier 3 — LLM fallback  (lowest confidence)
# ═══════════════════════════════════════════════════════════

_LLM_CLASSIFY_PROMPT = """\
You are a bug classifier. Given the error message and traceback below,
respond with EXACTLY ONE of these labels — nothing else:

  LINTING, SYNTAX, LOGIC, TYPE_ERROR, IMPORT, INDENTATION

Error message:
{error_message}

Traceback (truncated):
{traceback}

Label:"""

_VALID_LABELS = {bt.value for bt in BugType}


def _llm_classify(error_message: str, traceback: str) -> Optional[BugType]:
    """
    Ask the LLM for a classification. Returns None if the LLM is
    unavailable or returns an invalid label.
    """
    try:
        from backend.config import settings
        # Only attempt if an API key is configured
        if not settings.GOOGLE_API_KEY:
            return None

        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.messages import HumanMessage

        llm = ChatGoogleGenerativeAI(
            model=settings.LLM_MODEL,
            temperature=0.0,  # deterministic
            google_api_key=settings.GOOGLE_API_KEY,
        )

        prompt = _LLM_CLASSIFY_PROMPT.format(
            error_message=error_message[:500],
            traceback=traceback[:1000],
        )
        response = llm.invoke([HumanMessage(content=prompt)])
        label = response.content.strip().upper()

        if label in _VALID_LABELS:
            logger.info("BugClassifier: LLM classified as %s", label)
            return BugType(label)

        logger.warning("BugClassifier: LLM returned invalid label '%s'", label)
        return None

    except Exception as exc:
        logger.warning("BugClassifier: LLM fallback failed — %s", exc)
        return None


# ═══════════════════════════════════════════════════════════
# Main classifier
# ═══════════════════════════════════════════════════════════

def bug_classifier_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node — classify each test failure into a BugType.

    Reads from state:
        test_failures  (list of TestFailure dicts)

    Writes to state:
        classified_bugs  (list of ClassifiedBug dicts)
    """
    failures: List[Dict[str, Any]] = state.get("test_failures", [])

    classified: List[Dict[str, Any]] = []
    for fail in failures:
        error_msg = fail.get("error_message", "")
        tb = fail.get("traceback", "")

        bug_type, confidence = _classify(error_msg, tb)

        classified.append(
            ClassifiedBug(
                file=fail["file"],
                line=fail.get("line", 0),
                bug_type=bug_type,
                error_message=error_msg,
                traceback=tb,
            ).model_dump()
        )

        logger.debug(
            "  %s:%s → %s (confidence=%s)",
            fail["file"],
            fail.get("line", "?"),
            bug_type.value,
            confidence,
        )

    logger.info(
        "BugClassifier: classified %d failures → %s",
        len(classified),
        _summary(classified),
    )

    return {"classified_bugs": classified}


# ── Core classification logic ─────────────────────────────

def _classify(error_message: str, traceback: str) -> Tuple[BugType, str]:
    """
    Three-tier classification:
      1. Exact error-type regex  → confidence "high"
      2. Contextual keyword regex → confidence "medium"
      3. LLM fallback            → confidence "low"
      4. Default LOGIC           → confidence "default"

    Returns (BugType, confidence_label).
    """
    # Tier 1 — check error message first, then traceback
    for text, label in [(error_message, "high"), (traceback, "high")]:
        result = _match_rules(_TIER1_RULES, text)
        if result is not None:
            return result, label

    # Tier 2 — broader keyword rules on combined text
    combined = f"{error_message} {traceback}"
    result = _match_rules(_TIER2_RULES, combined)
    if result is not None:
        return result, "medium"

    # Tier 3 — LLM fallback
    llm_result = _llm_classify(error_message, traceback)
    if llm_result is not None:
        return llm_result, "low"

    # Tier 4 — default
    return BugType.LOGIC, "default"


def _match_rules(
    rules: List[Tuple[BugType, re.Pattern]],
    text: str,
) -> Optional[BugType]:
    """Run compiled regex rules against text. First match wins."""
    if not text:
        return None
    for bug_type, pattern in rules:
        if pattern.search(text):
            return bug_type
    return None


# ── Summary helper ─────────────────────────────────────────

def _summary(bugs: List[Dict[str, Any]]) -> str:
    """Produce a human-readable summary like 'IMPORT=2, LOGIC=1'."""
    counts: Dict[str, int] = {}
    for b in bugs:
        t = b["bug_type"]
        counts[t] = counts.get(t, 0) + 1
    return ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
