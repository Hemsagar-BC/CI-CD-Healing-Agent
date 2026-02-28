"""
Tests for RepoAnalyzerAgent helpers — _detect_language, _list_structure, _is_hidden, _in_skip_dir.
"""

import pytest
from pathlib import Path
from unittest.mock import patch
from backend.agents.repo_analyzer import (
    _detect_language,
    _discover_tests,
    _is_hidden,
    _in_skip_dir,
    _list_structure,
    MAX_STRUCTURE_ENTRIES,
)


class TestIsHidden:
    """Tests for hidden path detection."""

    def test_hidden_file(self):
        assert _is_hidden(Path(".gitignore")) is True

    def test_hidden_dir(self):
        assert _is_hidden(Path(".git/config")) is True

    def test_normal_file(self):
        assert _is_hidden(Path("src/main.py")) is False

    def test_nested_hidden(self):
        assert _is_hidden(Path("src/.cache/data")) is True


class TestInSkipDir:
    """Tests for skip directory detection."""

    def test_node_modules(self):
        root = Path("/project")
        p = Path("/project/node_modules/package/index.js")
        assert _in_skip_dir(p, root) is True

    def test_pycache(self):
        root = Path("/project")
        p = Path("/project/src/__pycache__/mod.pyc")
        assert _in_skip_dir(p, root) is True

    def test_normal_dir(self):
        root = Path("/project")
        p = Path("/project/src/utils/helper.py")
        assert _in_skip_dir(p, root) is False

    def test_venv(self):
        root = Path("/project")
        p = Path("/project/venv/lib/python3.10/site.py")
        assert _in_skip_dir(p, root) is True

    def test_outside_root(self):
        root = Path("/project")
        p = Path("/other/file.py")
        assert _in_skip_dir(p, root) is False


class TestDetectLanguage:
    """Tests for language detection."""

    def test_empty_dir(self, tmp_path):
        """Empty directory → 'unknown'."""
        assert _detect_language(tmp_path) == "unknown"

    def test_python_dominant(self, tmp_path):
        """More .py files → python."""
        (tmp_path / "app.py").write_text("x = 1")
        (tmp_path / "utils.py").write_text("y = 2")
        (tmp_path / "index.js").write_text("z = 3")
        assert _detect_language(tmp_path) == "python"

    def test_javascript_dominant(self, tmp_path):
        """More .js files → javascript."""
        (tmp_path / "app.js").write_text("const x = 1")
        (tmp_path / "index.js").write_text("const y = 2")
        (tmp_path / "test.py").write_text("z = 3")
        assert _detect_language(tmp_path) == "javascript"

    def test_skips_node_modules(self, tmp_path):
        """Files inside node_modules should be excluded."""
        nm = tmp_path / "node_modules" / "pkg"
        nm.mkdir(parents=True)
        (nm / "index.js").write_text("module.exports = {}")
        (tmp_path / "app.py").write_text("x = 1")
        assert _detect_language(tmp_path) == "python"


class TestDiscoverTests:
    """Tests for test file discovery."""

    def test_finds_python_tests(self, tmp_path):
        """Should find test_*.py files."""
        (tmp_path / "test_app.py").write_text("def test_x(): pass")
        (tmp_path / "app.py").write_text("x = 1")
        tests = _discover_tests(tmp_path, "python")
        assert "test_app.py" in tests

    def test_no_tests(self, tmp_path):
        """No test files → empty list."""
        (tmp_path / "app.py").write_text("x = 1")
        tests = _discover_tests(tmp_path, "python")
        assert tests == []


class TestListStructure:
    """Tests for structure listing."""

    def test_respects_max_depth(self, tmp_path):
        """Entries deeper than max_depth should be excluded."""
        deep = tmp_path / "a" / "b" / "c" / "d"
        deep.mkdir(parents=True)
        (deep / "file.txt").write_text("x")
        entries = _list_structure(tmp_path, max_depth=2)
        # "a/b/c/d/file.txt" has 5 parts → excluded at depth 2
        assert not any("file.txt" in e for e in entries)

    def test_skips_hidden(self, tmp_path):
        """Hidden directories should be excluded."""
        hidden = tmp_path / ".git"
        hidden.mkdir()
        (hidden / "config").write_text("x")
        (tmp_path / "app.py").write_text("y")
        entries = _list_structure(tmp_path)
        assert not any(".git" in e for e in entries)

    def test_caps_entries(self, tmp_path):
        """Should cap at MAX_STRUCTURE_ENTRIES."""
        for i in range(MAX_STRUCTURE_ENTRIES + 50):
            (tmp_path / f"file_{i:04d}.txt").write_text(str(i))
        entries = _list_structure(tmp_path)
        assert len(entries) <= MAX_STRUCTURE_ENTRIES
