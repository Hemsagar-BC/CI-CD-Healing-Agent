"""
Tests for ScoringAgent — _compute_score and scoring_node.
"""

import pytest
from backend.agents.scoring import _compute_score, scoring_node


# ──────────────────────────────────────────────
# _compute_score unit tests
# ──────────────────────────────────────────────


class TestComputeScore:
    """Tests for the pure scoring formula."""

    def test_perfect_score(self):
        """All fixed, CI passed, first try → 100."""
        score = _compute_score(5, 5, True, 1)
        assert score == 100.0

    def test_zero_failures_ci_passed(self):
        """No failures + CI passed → fix_ratio=1.0 → high score."""
        score = _compute_score(0, 0, True, 1)
        assert score == 100.0

    def test_zero_failures_ci_failed(self):
        """No failures + CI failed → fix_ratio=0.0."""
        score = _compute_score(0, 0, False, 1)
        # 0*60 + 0*30 + 1*10 = 10
        assert score == 10.0

    def test_no_fixes_applied(self):
        """Nothing fixed, CI failed → only efficiency component."""
        score = _compute_score(5, 0, False, 1)
        # 0*60 + 0*30 + 1*10 = 10
        assert score == 10.0

    def test_score_clamped_at_zero(self):
        """Score should never go below 0."""
        score = _compute_score(100, 0, False, 100)
        assert score >= 0.0

    def test_score_clamped_at_100(self):
        """Score should never exceed 100."""
        score = _compute_score(1, 1, True, 1)
        assert score <= 100.0

    def test_partial_fixes(self):
        """Half fixed, CI failed → 30 + 0 + efficiency."""
        score = _compute_score(10, 5, False, 1)
        assert 30.0 <= score <= 40.0

    def test_efficiency_decreases_with_iterations(self):
        """More iterations → lower score."""
        score_fast = _compute_score(5, 5, True, 1)
        score_slow = _compute_score(5, 5, True, 5)
        assert score_fast > score_slow

    def test_iteration_zero_safe(self):
        """iterations=0 should not crash (max(0,1) guard)."""
        score = _compute_score(5, 5, True, 0)
        assert 0 <= score <= 100

    def test_fix_ratio_capped_at_one(self):
        """Even if fixes_applied > total_failures, ratio is capped."""
        score = _compute_score(2, 5, True, 1)
        assert score <= 100.0


# ──────────────────────────────────────────────
# scoring_node integration tests
# ──────────────────────────────────────────────


class TestScoringNode:
    """Tests for the full LangGraph node."""

    def _build_state(self, **overrides):
        """Build a minimal valid AgentState for scoring."""
        state = {
            "run_id": "test-run-001",
            "repo_metadata": {"repo_url": "https://github.com/test/repo"},
            "branch_name": "ai-fix/test",
            "patches": [
                {"file": "app.py", "bug_type": "SYNTAX", "line": 10, "applied": True},
                {"file": "utils.py", "bug_type": "IMPORT", "line": 1, "applied": False},
            ],
            "ci_runs": [
                {"iteration": 1, "status": "FAILED"},
            ],
            "iteration": 1,
            "ci_passed": False,
        }
        state.update(overrides)
        return state

    def test_returns_results_key(self):
        """Node must return a dict with 'results' key."""
        result = scoring_node(self._build_state())
        assert "results" in result
        assert isinstance(result["results"], dict)

    def test_results_payload_shape(self):
        """Results payload should have all required fields."""
        result = scoring_node(self._build_state())
        payload = result["results"]
        assert "repo_url" in payload
        assert "branch_name" in payload
        assert "total_failures" in payload
        assert "fixes_applied" in payload
        assert "score" in payload
        assert "fixes" in payload
        assert "ci_runs" in payload

    def test_score_within_bounds(self):
        """Score in results should be 0–100."""
        result = scoring_node(self._build_state())
        assert 0.0 <= result["results"]["score"] <= 100.0

    def test_ci_passed_status(self):
        """If CI passed, final_status should be PASSED."""
        result = scoring_node(self._build_state(ci_passed=True))
        assert result["results"]["final_status"] == "PASSED"

    def test_ci_failed_status(self):
        """If CI failed, final_status should be FAILED."""
        result = scoring_node(self._build_state(ci_passed=False))
        assert result["results"]["final_status"] == "FAILED"

    def test_empty_patches(self):
        """Node should handle empty patches gracefully."""
        result = scoring_node(self._build_state(patches=[]))
        assert result["results"]["total_failures"] == 0
        assert result["results"]["fixes_applied"] == 0

    def test_malformed_ci_run_skipped(self):
        """Malformed CI run dicts should be skipped, not crash."""
        result = scoring_node(self._build_state(ci_runs=[{"bad": "data"}]))
        # Should still produce results without crashing
        assert "results" in result

    def test_unique_file_counting(self):
        """Duplicate files in patches should count as one failure."""
        patches = [
            {"file": "app.py", "bug_type": "SYNTAX", "line": 10, "applied": True},
            {"file": "app.py", "bug_type": "IMPORT", "line": 1, "applied": True},
        ]
        result = scoring_node(self._build_state(patches=patches))
        assert result["results"]["total_failures"] == 1
        assert result["results"]["fixes_applied"] == 1
