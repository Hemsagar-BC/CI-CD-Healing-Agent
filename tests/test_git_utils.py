"""
Tests for git_utils — branch name sanitisation and safety guards.
"""

import pytest
from backend.utils.git_utils import build_branch_name, _sanitise_part


class TestSanitisePart:
    """Tests for _sanitise_part."""

    def test_normal_string(self):
        assert _sanitise_part("hello", "field") == "HELLO"

    def test_spaces_to_underscores(self):
        result = _sanitise_part("hello world", "field")
        assert " " not in result
        assert result == "HELLO_WORLD"

    def test_special_chars_removed(self):
        result = _sanitise_part("he@llo!wo#rld", "field")
        # Should only contain uppercase alphanumerics and underscores
        assert all(c.isalnum() or c == "_" for c in result)

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            _sanitise_part("", "field")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError):
            _sanitise_part("   ", "field")

    def test_special_chars_only_raises(self):
        with pytest.raises(ValueError):
            _sanitise_part("@#$%", "field")


class TestBuildBranchName:
    """Tests for branch name building."""

    def test_returns_string(self):
        name = build_branch_name("Alpha", "Dev")
        assert isinstance(name, str)
        assert len(name) > 0

    def test_ends_with_ai_fix(self):
        name = build_branch_name("TeamA", "LeaderB")
        assert name.endswith("_AI_FIX")

    def test_uppercase(self):
        name = build_branch_name("myteam", "myleader")
        assert name == name.upper()

    def test_includes_team_and_leader(self):
        name = build_branch_name("Alpha", "Dev")
        assert "ALPHA" in name
        assert "DEV" in name

    def test_no_double_underscores(self):
        name = build_branch_name("Team  A", "Leader  B")
        assert "__" not in name

    def test_valid_format(self):
        """Branch name should match TEAM_LEADER_AI_FIX pattern."""
        import re
        name = build_branch_name("Alpha", "Beta")
        assert re.fullmatch(r"[A-Z0-9]+(?:_[A-Z0-9]+)*_AI_FIX", name)

    def test_empty_team_raises(self):
        with pytest.raises(ValueError):
            build_branch_name("", "Leader")

    def test_empty_leader_raises(self):
        with pytest.raises(ValueError):
            build_branch_name("Team", "")
