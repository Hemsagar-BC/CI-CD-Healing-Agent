"""
Pydantic schemas for request/response models and internal data structures.
Aligned with the results.json schema from the PRD.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Enums
# ──────────────────────────────────────────────

class BugType(str, Enum):
    LINTING = "LINTING"
    SYNTAX = "SYNTAX"
    LOGIC = "LOGIC"
    TYPE_ERROR = "TYPE_ERROR"
    IMPORT = "IMPORT"
    INDENTATION = "INDENTATION"


class FixStatus(str, Enum):
    FIXED = "FIXED"
    FAILED = "FAILED"


class RunStatus(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"


class PipelinePhase(str, Enum):
    QUEUED = "QUEUED"
    CLONING = "CLONING"
    RUNNING_TESTS = "RUNNING_TESTS"
    CLASSIFYING = "CLASSIFYING"
    GENERATING_FIX = "GENERATING_FIX"
    COMMITTING = "COMMITTING"
    MONITORING_CI = "MONITORING_CI"
    SCORING = "SCORING"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


class NodeLogLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


# ──────────────────────────────────────────────
# API Request / Response
# ──────────────────────────────────────────────

class RunAgentRequest(BaseModel):
    """POST /run-agent request body."""
    repo_url: str
    team_name: str
    leader_name: str


class RunAgentResponse(BaseModel):
    """POST /run-agent response body."""
    run_id: str


class NodeLog(BaseModel):
    """Structured log entry emitted after each LangGraph node execution."""
    node: str
    phase: PipelinePhase
    level: NodeLogLevel = NodeLogLevel.INFO
    iteration: int = 0
    duration_ms: int = 0
    message: str = ""
    metrics: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    error: Optional[str] = None


class StatusResponse(BaseModel):
    """GET /status/{run_id} response body."""
    run_id: str
    phase: PipelinePhase
    iteration: int = 0
    message: str = ""
    node_logs: List[NodeLog] = Field(default_factory=list)


# ──────────────────────────────────────────────
# results.json schema
# ──────────────────────────────────────────────

class FixRecord(BaseModel):
    """Single fix entry inside results.json."""
    file: str
    bug_type: str
    line: int
    commit_message: str
    status: FixStatus


class CIRunRecord(BaseModel):
    """Single CI run entry inside results.json."""
    iteration: int
    status: RunStatus
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ResultsPayload(BaseModel):
    """Complete results.json schema (PRD §10)."""
    repo_url: str
    branch_name: str
    total_failures: int = 0
    fixes_applied: int = 0
    final_status: RunStatus = RunStatus.FAILED
    iterations: int = 0
    score: float = 0.0
    fixes: List[FixRecord] = Field(default_factory=list)
    ci_runs: List[CIRunRecord] = Field(default_factory=list)


# ──────────────────────────────────────────────
# Internal: test failure detail
# ──────────────────────────────────────────────

class TestFailure(BaseModel):
    """Parsed test failure extracted by TestRunnerAgent."""
    file: str
    test_name: str
    line: int
    error_message: str
    traceback: str = ""


# ──────────────────────────────────────────────
# Internal: repo metadata
# ──────────────────────────────────────────────

class RepoMetadata(BaseModel):
    """Output of RepoAnalyzerAgent."""
    repo_url: str
    clone_path: str
    language: str
    test_files: List[str] = Field(default_factory=list)
    structure: List[str] = Field(default_factory=list)


# ──────────────────────────────────────────────
# Internal: classified bug
# ──────────────────────────────────────────────

class ClassifiedBug(BaseModel):
    """Bug with an assigned classification."""
    file: str
    line: int
    bug_type: BugType
    error_message: str
    traceback: str = ""


# ──────────────────────────────────────────────
# Internal: generated fix / patch
# ──────────────────────────────────────────────

class PatchResult(BaseModel):
    """Output of FixGeneratorAgent for a single file."""
    file: str
    line: int
    bug_type: str
    original_code: str
    fixed_code: str
    explanation: str
    applied: bool = False
