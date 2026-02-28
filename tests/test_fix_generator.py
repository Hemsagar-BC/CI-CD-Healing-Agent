"""
Tests for fix_generator helpers — _strip_fences, _validate_python_syntax.
"""

import pytest
from backend.agents.fix_generator import _strip_fences, _validate_python_syntax


class TestStripFences:
    """Tests for markdown fence removal."""

    def test_no_fences(self):
        code = "x = 1\ny = 2"
        assert _strip_fences(code) == code

    def test_python_fences(self):
        code = "```python\nx = 1\n```"
        assert _strip_fences(code) == "x = 1"

    def test_generic_fences(self):
        code = "```\nx = 1\n```"
        assert _strip_fences(code) == "x = 1"

    def test_only_opening_fence(self):
        code = "```python\nx = 1"
        assert _strip_fences(code) == "x = 1"

    def test_empty_string(self):
        assert _strip_fences("") == ""

    def test_fence_with_extra_whitespace(self):
        code = "```python\nx = 1\n  ```"
        # Trailing fence has whitespace but strip() handles it
        assert "x = 1" in _strip_fences(code)


class TestValidatePythonSyntax:
    """Tests for syntax validation."""

    def test_valid_code(self):
        """Valid Python should not raise."""
        _validate_python_syntax("x = 1\nprint(x)", "test.py")

    def test_invalid_code(self):
        """Invalid Python should raise SyntaxError."""
        with pytest.raises(SyntaxError):
            _validate_python_syntax("def foo(\n  return", "test.py")

    def test_empty_code(self):
        """Empty string is valid Python."""
        _validate_python_syntax("", "test.py")

    def test_class_definition(self):
        """Class with methods should parse fine."""
        code = (
            "class Foo:\n"
            "    def bar(self):\n"
            "        return 42\n"
        )
        _validate_python_syntax(code, "test.py")

    def test_syntax_error_detail(self):
        """SyntaxError should include filename."""
        with pytest.raises(SyntaxError) as exc_info:
            _validate_python_syntax("x === 1", "my_file.py")
        assert "my_file.py" in str(exc_info.value)
