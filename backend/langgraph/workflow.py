"""
LangGraph workflow — the central orchestration graph.
─────────────────────────────────────────────────────
Implements the flow from ARCHITECTURE.md §4:

    START → RepoAnalyzer → TestRunner → BugClassifier
          → FixGenerator → GitOps → CIMonitor
          → (conditional) → ScoringAgent → END
                ↑                     │
                └──── RetryLoop ◄─────┘  (if CI fails & retries left)
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, Literal

from langgraph.graph import END, StateGraph

from backend.agents.repo_analyzer import repo_analyzer_node
from backend.agents.test_runner import test_runner_node
from backend.agents.bug_classifier import bug_classifier_node
from backend.agents.fix_generator import fix_generator_node
from backend.agents.git_ops import git_ops_node
from backend.agents.ci_monitor import ci_monitor_node
from backend.agents.scoring import scoring_node
from backend.config import settings
from backend.langgraph.state import AgentState

logger = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────
# Instrumented wrapper factory
# ────────────────────────────────────────────────────────────

def _timed_wrapper(node_fn, label: str):
    """
    Return a wrapper that executes *node_fn*, measures wall-clock
    duration, and injects ``_node_timing`` into the returned dict
    so the API layer can read it for structured logs.
    """

    def wrapper(state: AgentState) -> Dict[str, Any]:
        t0 = time.perf_counter()
        try:
            result = node_fn(state)
            if not isinstance(result, dict):
                result = {}
            result["_node_timing"] = {
                "node": label,
                "duration_ms": int((time.perf_counter() - t0) * 1000),
            }
            return result
        except Exception as exc:
            duration = int((time.perf_counter() - t0) * 1000)
            logger.exception("%s failed after %dms", label, duration)
            return {
                "error": str(exc),
                "_node_timing": {
                    "node": label,
                    "duration_ms": duration,
                },
            }

    wrapper.__name__ = f"_{label}"
    wrapper.__doc__ = f"Instrumented wrapper for {label}"
    return wrapper


# ────────────────────────────────────────────────────────────
# Build instrumented wrappers for every agent node
# ────────────────────────────────────────────────────────────

_repo_analyzer = _timed_wrapper(repo_analyzer_node, "repo_analyzer")
_test_runner = _timed_wrapper(test_runner_node, "test_runner")
_bug_classifier = _timed_wrapper(bug_classifier_node, "bug_classifier")
_fix_generator = _timed_wrapper(fix_generator_node, "fix_generator")
_git_ops = _timed_wrapper(git_ops_node, "git_ops")
_ci_monitor = _timed_wrapper(ci_monitor_node, "ci_monitor")
_scoring = _timed_wrapper(scoring_node, "scoring")


def _increment_iteration(state: AgentState) -> Dict[str, Any]:
    """Bump the iteration counter before re-entering the retry loop."""
    new_iter = state.get("iteration", 1) + 1
    logger.info("RetryLoop: incrementing iteration to %d", new_iter)
    return {"iteration": new_iter}


# ────────────────────────────────────────────────────────────
# Conditional edge: decide whether to retry or finish
# ────────────────────────────────────────────────────────────

def _should_retry(state: AgentState) -> Literal["retry", "finish", "error"]:
    """
    After CIMonitor, decide next step:
      - 'finish'  → CI passed  → go to ScoringAgent
      - 'retry'   → CI failed and retries remain → loop back
      - 'error'   → fatal error or retries exhausted → go to ScoringAgent
    """
    if state.get("error"):
        logger.warning("Workflow: error detected — going to scoring")
        return "error"

    ci_passed = state.get("ci_passed", False)
    if ci_passed:
        logger.info("Workflow: CI passed — proceeding to scoring")
        return "finish"

    iteration = state.get("iteration", 1)
    max_retries = state.get("max_retries", settings.MAX_RETRIES)

    if iteration >= max_retries:
        logger.warning("Workflow: retry limit (%d) reached — proceeding to scoring", max_retries)
        return "error"

    logger.info("Workflow: CI failed — retrying (iteration %d/%d)", iteration, max_retries)
    return "retry"


def _early_exit(state: AgentState) -> Literal["continue", "skip"]:
    """
    After TestRunner: if all tests already pass, skip fix/commit cycle
    and go directly to scoring.
    """
    if state.get("tests_passed", False):
        logger.info("Workflow: all tests passed on first run — skipping to scoring")
        return "skip"
    return "continue"


# ────────────────────────────────────────────────────────────
# Build the graph
# ────────────────────────────────────────────────────────────

def build_workflow() -> StateGraph:
    """
    Construct and compile the LangGraph StateGraph.

    Returns a compiled graph ready to be invoked with an initial AgentState.
    """
    graph = StateGraph(AgentState)

    # ── Add nodes ──────────────────────────────────────
    graph.add_node("repo_analyzer", _repo_analyzer)
    graph.add_node("test_runner", _test_runner)
    graph.add_node("bug_classifier", _bug_classifier)
    graph.add_node("fix_generator", _fix_generator)
    graph.add_node("git_ops", _git_ops)
    graph.add_node("ci_monitor", _ci_monitor)
    graph.add_node("scoring", _scoring)
    graph.add_node("increment_iteration", _increment_iteration)

    # ── Set entry point ────────────────────────────────
    graph.set_entry_point("repo_analyzer")

    # ── Linear edges ───────────────────────────────────
    graph.add_edge("repo_analyzer", "test_runner")

    # After test_runner: skip fix cycle if tests already pass
    graph.add_conditional_edges(
        "test_runner",
        _early_exit,
        {
            "continue": "bug_classifier",
            "skip": "scoring",
        },
    )

    graph.add_edge("bug_classifier", "fix_generator")
    graph.add_edge("fix_generator", "git_ops")
    graph.add_edge("git_ops", "ci_monitor")

    # After ci_monitor: conditional retry loop
    graph.add_conditional_edges(
        "ci_monitor",
        _should_retry,
        {
            "finish": "scoring",
            "retry": "increment_iteration",
            "error": "scoring",
        },
    )

    # Retry loop feeds back into test_runner
    graph.add_edge("increment_iteration", "test_runner")

    # Scoring → END
    graph.add_edge("scoring", END)

    return graph.compile()


# ── Module-level compiled workflow ──────────────────────────
workflow = build_workflow()
