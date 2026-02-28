"""
Tests for config.py — Settings validation and defaults.
"""

import pytest
from backend.config import Settings


class TestSettingsDefaults:
    """Tests for default configuration values."""

    def test_default_model(self):
        """Default LLM model should be gemini-2.0-flash."""
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="test")
        assert s.LLM_MODEL == "gemini-2.0-flash"

    def test_default_temperature(self):
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="test")
        assert s.LLM_TEMPERATURE == 0.2

    def test_default_max_retries(self):
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="test")
        assert s.MAX_RETRIES == 5

    def test_default_docker_timeout(self):
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="test")
        assert s.DOCKER_TIMEOUT == 120

    def test_default_port(self):
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="test")
        assert s.API_PORT == 8000


class TestSettingsValidation:
    """Tests for field validation."""

    def test_temperature_too_high(self):
        """Temperature > 2.0 should fail."""
        with pytest.raises(Exception):
            Settings(
                GITHUB_TOKEN="test",
                GOOGLE_API_KEY="test",
                LLM_TEMPERATURE=3.0,
            )

    def test_temperature_negative(self):
        """Temperature < 0 should fail."""
        with pytest.raises(Exception):
            Settings(
                GITHUB_TOKEN="test",
                GOOGLE_API_KEY="test",
                LLM_TEMPERATURE=-0.5,
            )

    def test_max_retries_zero(self):
        """MAX_RETRIES < 1 should fail."""
        with pytest.raises(Exception):
            Settings(
                GITHUB_TOKEN="test",
                GOOGLE_API_KEY="test",
                MAX_RETRIES=0,
            )

    def test_docker_timeout_too_low(self):
        """DOCKER_TIMEOUT < 10 should fail."""
        with pytest.raises(Exception):
            Settings(
                GITHUB_TOKEN="test",
                GOOGLE_API_KEY="test",
                DOCKER_TIMEOUT=5,
            )

    def test_port_too_high(self):
        """Port > 65535 should fail."""
        with pytest.raises(Exception):
            Settings(
                GITHUB_TOKEN="test",
                GOOGLE_API_KEY="test",
                API_PORT=70000,
            )


class TestSettingsProperties:
    """Tests for computed properties."""

    def test_clone_dir_is_path(self):
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="test")
        assert hasattr(s.CLONE_DIR, "mkdir")

    def test_results_dir_is_path(self):
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="test")
        assert hasattr(s.RESULTS_DIR, "mkdir")

    def test_docker_image_alias(self):
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="test")
        assert s.DOCKER_IMAGE == s.SANDBOX_DOCKER_IMAGE

    def test_github_token_stripped(self):
        s = Settings(GITHUB_TOKEN="  test  ", GOOGLE_API_KEY="test")
        assert s.GITHUB_TOKEN == "test"

    def test_google_api_key_stripped(self):
        s = Settings(GITHUB_TOKEN="test", GOOGLE_API_KEY="  key  ")
        assert s.GOOGLE_API_KEY == "key"
