"""
Docker sandbox executor.
All test execution runs inside an isolated Docker container to prevent
unsafe code execution. Captures stdout and stderr logs (PRD §11).

Security constraints applied to every container:
  • Network disabled — no internet access.
  • Memory capped (default 512 MB).
  • CPU capped (default 1 core).
  • PIDs limited (default 256) — prevents fork bombs.
  • /tmp mounted as tmpfs — writable scratch space.
  • Strict timeout — container is force-killed on expiry.
  • Guaranteed cleanup — container removed in all code paths.
"""

from __future__ import annotations

import logging
from typing import Dict, Optional

import docker
from docker.errors import ContainerError, ImageNotFound
from requests.exceptions import ConnectionError as RequestsConnectionError, ReadTimeout

from backend.config import settings

logger = logging.getLogger(__name__)

# ── Default resource limits ────────────────────────────────
_DEFAULT_MEM_LIMIT = "512m"         # max memory
_DEFAULT_CPU_NANO = 1_000_000_000   # 1 CPU core (in nano-cpus)
_DEFAULT_PIDS_LIMIT = 256           # max concurrent processes


class SandboxExecutor:
    """
    Wraps the Docker SDK to execute test commands in a fully isolated container.

    Lifecycle for every invocation:
      1. Resolve the Docker image for the target language.
      2. Ensure the image exists locally (pull if needed).
      3. Create + start the container with strict resource limits.
      4. Wait for completion (or force-kill on timeout).
      5. Capture stdout and stderr separately.
      6. Remove the container (guaranteed via finally).
    """

    def __init__(
        self,
        image: str | None = None,
        timeout: int | None = None,
        mem_limit: str = _DEFAULT_MEM_LIMIT,
        cpu_nano: int = _DEFAULT_CPU_NANO,
        pids_limit: int = _DEFAULT_PIDS_LIMIT,
    ):
        self.image = image or settings.DOCKER_IMAGE
        self.timeout = timeout or settings.DOCKER_TIMEOUT
        self.mem_limit = mem_limit
        self.cpu_nano = cpu_nano
        self.pids_limit = pids_limit
        self._client: docker.DockerClient | None = None

    @property
    def client(self) -> docker.DockerClient:
        """Lazy Docker client — only connects when actually needed."""
        if self._client is None:
            self._client = docker.from_env()
        return self._client

    # ── public ──────────────────────────────────────────

    def run_tests(
        self,
        repo_path: str,
        command: str,
        language: str = "python",
        env_vars: Optional[Dict[str, str]] = None,
    ) -> Dict[str, str]:
        """
        Execute a test command inside the sandbox container.

        Args:
            repo_path: Absolute path to the cloned repository on the host.
            command:   Shell command to run (e.g. 'pytest -v').
            language:  Programming language (used to pick the right image).
            env_vars:  Optional environment variables passed to container.

        Returns:
            dict with keys 'stdout', 'stderr', and 'exit_code'.
        """
        image = self._resolve_image(language)
        self._ensure_image(image)

        volumes = {repo_path: {"bind": "/workspace", "mode": "rw"}}
        environment = env_vars or {}

        logger.info("Sandbox: running '%s' in image %s (timeout=%ds)", command, image, self.timeout)

        container = None
        try:
            # ── 1. Create and start the container ──────────
            container = self.client.containers.run(
                image=image,
                command=["sh", "-c", command],  # list form avoids shell-injection
                volumes=volumes,
                environment=environment,
                working_dir="/workspace",
                stdout=True,
                stderr=True,
                detach=True,
                # ── Resource limits ────────────────────────
                mem_limit=self.mem_limit,        # memory cap
                nano_cpus=self.cpu_nano,         # CPU cap (1 core = 1e9)
                pids_limit=self.pids_limit,      # prevent fork bombs
                network_disabled=True,           # no internet access
                # ── Writable scratch space ─────────────────
                tmpfs={"/tmp": "size=64M"},
            )

            # ── 2. Wait for completion (with timeout) ─────
            result = container.wait(timeout=self.timeout)
            exit_code = result.get("StatusCode", -1)
            timed_out = False

        except (RequestsConnectionError, ReadTimeout):
            # container.wait() raises these when the timeout fires
            logger.warning("Sandbox: container timed out after %ds — killing", self.timeout)
            exit_code = 124  # conventional timeout exit code
            timed_out = True

        except ContainerError as exc:
            logger.error("Sandbox: container error — %s", exc)
            self._safe_remove(container)
            return {
                "stdout": "",
                "stderr": str(exc),
                "exit_code": "1",
            }

        except Exception as exc:
            logger.exception("Sandbox: unexpected error during execution")
            self._safe_remove(container)
            return {
                "stdout": "",
                "stderr": f"Sandbox error: {exc}",
                "exit_code": "1",
            }

        # ── 3. Capture logs + cleanup (always) ────────────
        try:
            # Force-kill if still running (timeout or other edge-case)
            if container is not None:
                try:
                    container.kill()
                except docker.errors.APIError:
                    pass  # already stopped — that's fine

            stdout = self._safe_logs(container, stdout=True, stderr=False)
            stderr = self._safe_logs(container, stdout=False, stderr=True)

            if timed_out:
                stderr += f"\n[SANDBOX] Container killed after {self.timeout}s timeout."

            logger.info(
                "Sandbox: exit_code=%d, timed_out=%s, stdout=%d chars, stderr=%d chars",
                exit_code, timed_out, len(stdout), len(stderr),
            )

            return {
                "stdout": stdout,
                "stderr": stderr,
                "exit_code": str(exit_code),
            }

        finally:
            # ── 4. Guaranteed container removal ───────────
            self._safe_remove(container)

    # ── private helpers ─────────────────────────────────

    def _resolve_image(self, language: str) -> str:
        """Pick a Docker image tag based on language."""
        mapping = {
            "python": self.image,
            "javascript": "node:18-slim",
            "typescript": "node:18-slim",
            "java": "maven:3.9-eclipse-temurin-17",
            "go": "golang:1.21-alpine",
        }
        return mapping.get(language.lower(), self.image)

    def _ensure_image(self, image: str) -> None:
        """Pull the image if it doesn't exist locally."""
        try:
            self.client.images.get(image)
        except ImageNotFound:
            logger.info("Pulling Docker image: %s …", image)
            self.client.images.pull(image)

    @staticmethod
    def _safe_logs(
        container,
        stdout: bool = True,
        stderr: bool = False,
    ) -> str:
        """Read container logs, returning empty string on failure."""
        if container is None:
            return ""
        try:
            return container.logs(stdout=stdout, stderr=stderr).decode(
                "utf-8", errors="replace"
            )
        except Exception:
            return ""

    @staticmethod
    def _safe_remove(container) -> None:
        """Remove a container if it exists, suppressing errors."""
        if container is None:
            return
        try:
            container.remove(force=True)
            logger.debug("Sandbox: container %s removed", container.short_id)
        except Exception:
            logger.warning("Sandbox: failed to remove container %s", getattr(container, "short_id", "?"))


# ── Module-level convenience instance (lazy — no Docker connection at import) ──
sandbox = SandboxExecutor()
