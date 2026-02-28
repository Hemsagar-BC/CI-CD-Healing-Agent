"""
LangGraph shared state definition.
───────────────────────────────────
All agent nodes read from / write to this TypedDict.
LangGraph uses it as the graph's state schema.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    """
    Shared mutable state flowing through the LangGraph workflow.

    Keys are populated incrementally as each node executes.
    Using total=False so nodes can write only the keys they own.
    """

    # ── Inputs (set at workflow start) ──────────────────
    run_id: str
    repo_url: str
    team_name: str
    leader_name: str

    # ── RepoAnalyzerAgent outputs ───────────────────────
    repo_metadata: Dict[str, Any]
    #   { repo_url, clone_path, language, test_files, structure }

    # ── TestRunnerAgent outputs ─────────────────────────
    test_output: str               # raw combined stdout+stderr
    test_failures: List[Dict]      # list of TestFailure dicts
    tests_passed: bool

    # ── BugClassifierAgent outputs ──────────────────────
    classified_bugs: List[Dict]    # list of ClassifiedBug dicts

    # ── FixGeneratorAgent outputs ───────────────────────
    patches: List[Dict]            # list of PatchResult dicts

    # ── GitOpsAgent outputs ─────────────────────────────
    branch_name: str
    commit_shas: List[str]

    # ── CIMonitorAgent outputs ──────────────────────────
    ci_passed: bool
    ci_runs: List[Dict]            # list of CIRunRecord dicts

    # ── ScoringAgent outputs ────────────────────────────
    results: Dict[str, Any]        # full ResultsPayload dict

    # ── Loop control ────────────────────────────────────
    iteration: int
    max_retries: int
    error: Optional[str]           # populated if a node fails fatally
