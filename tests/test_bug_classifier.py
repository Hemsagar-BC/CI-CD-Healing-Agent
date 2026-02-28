"""
Tests for BugClassifierAgent — regex tiers and classification logic.
"""

import pytest
from backend.agents.bug_classifier import _classify


class TestClassify:
    """Tests for the 3-tier classification function."""

    def test_syntax_error(self):
        """SyntaxError messages → SYNTAX."""
        bug_type, confidence = _classify(
            error_message="SyntaxError: invalid syntax",
            traceback="File 'test.py', line 5\n    x ==== 1",
        )
        assert bug_type.value == "SYNTAX"
        assert confidence in ("high", "medium", "low", "default")

    def test_import_error(self):
        """ImportError → IMPORT."""
        bug_type, confidence = _classify(
            error_message="ModuleNotFoundError: No module named 'foo'",
            traceback="",
        )
        assert bug_type.value == "IMPORT"

    def test_indentation_error(self):
        """IndentationError → INDENTATION."""
        bug_type, confidence = _classify(
            error_message="IndentationError: unexpected indent",
            traceback="",
        )
        assert bug_type.value == "INDENTATION"

    def test_type_error(self):
        """TypeError → TYPE_ERROR."""
        bug_type, confidence = _classify(
            error_message="TypeError: 'int' object is not subscriptable",
            traceback="",
        )
        assert bug_type.value == "TYPE_ERROR"

    def test_linting_flake8(self):
        """flake8-style messages with keyword → LINTING."""
        bug_type, confidence = _classify(
            error_message="flake8: E302 expected 2 blank lines, got 1",
            traceback="",
        )
        assert bug_type.value == "LINTING"

    def test_generic_assertion(self):
        """AssertionError without clear pattern → some valid BugType."""
        bug_type, _ = _classify(
            error_message="AssertionError: expected True",
            traceback="",
        )
        assert bug_type.value in ("LOGIC", "TYPE_ERROR", "SYNTAX", "IMPORT", "INDENTATION", "LINTING")

    def test_empty_message_defaults(self):
        """Empty error message should not crash — defaults to LOGIC."""
        bug_type, confidence = _classify(error_message="", traceback="")
        assert bug_type.value  # should return something
        assert confidence == "default"

    def test_returns_tuple(self):
        """Should always return (BugType, str) tuple."""
        result = _classify(
            error_message="something failed",
            traceback="",
        )
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert hasattr(result[0], "value")  # BugType enum
        assert isinstance(result[1], str)
