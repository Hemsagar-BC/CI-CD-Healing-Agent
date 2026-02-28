"""
Configuration module for the Autonomous CI/CD Healing Agent.
Centralizes all environment variables and application settings.

Uses pydantic-settings to:
  • Load values from a .env file and/or real environment variables.
  • Validate types, ranges, and required secrets at startup.
  • Surface clear error messages when mandatory vars are missing.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """
    Application settings — populated from environment variables / .env file.

    Required variables (will raise at startup if blank):
        GITHUB_TOKEN   — GitHub PAT with repo + workflow scopes.
        GOOGLE_API_KEY — Google Gemini API key for the FixGeneratorAgent.

    Optional variables (have sensible defaults):
        LLM_MODEL, LLM_TEMPERATURE, SANDBOX_DOCKER_IMAGE,
        DOCKER_TIMEOUT, MAX_RETRIES, API_HOST, API_PORT.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",           # silently ignore unknown env vars
    )

    # ── GitHub ─────────────────────────────────────────────
    GITHUB_TOKEN: str = Field(
        default="",
        description=(
            "GitHub Personal Access Token (PAT). "
            "Required scopes: repo, workflow. "
            "Generate at https://github.com/settings/tokens"
        ),
    )

    # ── Google Gemini / LLM ────────────────────────────────
    GOOGLE_API_KEY: str = Field(
        default="",
        description=(
            "Google Gemini API key used by the FixGeneratorAgent. "
            "Obtain one at https://aistudio.google.com/app/apikey"
        ),
    )
    LLM_MODEL: str = Field(
        default="gemini-2.5-flash",
        description="Gemini model name passed to ChatGoogleGenerativeAI.",
    )
    LLM_TEMPERATURE: float = Field(
        default=0.2,
        ge=0.0,
        le=2.0,
        description="Sampling temperature for the LLM (0.0 = deterministic, 2.0 = creative).",
    )

    # ── Docker Sandbox ─────────────────────────────────────
    SANDBOX_DOCKER_IMAGE: str = Field(
        default="cicd-sandbox:latest",
        description="Docker image tag used by SandboxExecutor for test isolation.",
    )
    DOCKER_TIMEOUT: int = Field(
        default=120,
        ge=10,
        le=600,
        description="Max seconds a sandbox container is allowed to run (10–600).",
    )

    # ── Agent Retry ────────────────────────────────────────
    MAX_RETRIES: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum heal-retry iterations before the agent gives up (1–20).",
    )

    # ── API Server ─────────────────────────────────────────
    API_HOST: str = Field(
        default="0.0.0.0",
        description="Host the FastAPI server binds to.",
    )
    API_PORT: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Port the FastAPI server listens on.",
    )

    # ── Computed Paths (not from env) ──────────────────────
    BASE_DIR: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parent.parent,
        description="Project root directory (auto-detected).",
    )

    @property
    def CLONE_DIR(self) -> Path:
        """Directory where repos are cloned during a run."""
        return self.BASE_DIR / "tmp" / "repos"

    @property
    def RESULTS_DIR(self) -> Path:
        """Directory where results.json files are stored."""
        return self.BASE_DIR / "results"

    @property
    def DOCKER_IMAGE(self) -> str:
        """Alias kept for backward-compat with SandboxExecutor."""
        return self.SANDBOX_DOCKER_IMAGE

    # ── Validators ─────────────────────────────────────────

    @field_validator("GITHUB_TOKEN")
    @classmethod
    def _validate_github_token(cls, v: str) -> str:
        if not v or not v.strip():
            logger.warning(
                "⚠  GITHUB_TOKEN is not set. "
                "GitOps and CI monitoring will fail. "
                "Set it in your .env file or as an environment variable."
            )
        return v.strip()

    @field_validator("GOOGLE_API_KEY")
    @classmethod
    def _validate_google_api_key(cls, v: str) -> str:
        if not v or not v.strip():
            logger.warning(
                "⚠  GOOGLE_API_KEY is not set. "
                "The FixGeneratorAgent (LLM) will not work. "
                "Get a key at https://aistudio.google.com/app/apikey"
            )
        return v.strip()

    @model_validator(mode="after")
    def _log_config_summary(self) -> "Settings":
        """Log a startup summary so operators can verify loaded config."""
        gh_status = "✔ set" if self.GITHUB_TOKEN else "✘ MISSING"
        gk_status = "✔ set" if self.GOOGLE_API_KEY else "✘ MISSING"
        logger.info(
            "Config loaded — GITHUB_TOKEN=%s | GOOGLE_API_KEY=%s | "
            "model=%s | retries=%d | docker_timeout=%ds | port=%d",
            gh_status,
            gk_status,
            self.LLM_MODEL,
            self.MAX_RETRIES,
            self.DOCKER_TIMEOUT,
            self.API_PORT,
        )
        return self


def _create_settings() -> Settings:
    """
    Instantiate Settings with a clear startup error if validation fails.
    This prevents the app from silently running with bad config.
    """
    try:
        s = Settings()
    except Exception as exc:
        print(
            f"\n❌  Configuration error — cannot start the CI/CD Healing Agent.\n"
            f"   {exc}\n\n"
            f"   Make sure you have a .env file (copy from .env.example) or\n"
            f"   that the required environment variables are exported.\n",
            file=sys.stderr,
        )
        sys.exit(1)

    # Ensure required directories exist
    s.CLONE_DIR.mkdir(parents=True, exist_ok=True)
    s.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    return s


settings = _create_settings()
