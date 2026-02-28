"""
Tests for the FastAPI API endpoints.
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


class TestHealthEndpoint:
    """Tests for GET /health."""

    def test_health_returns_ok(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestRunAgentEndpoint:
    """Tests for POST /api/run-agent."""

    def test_run_agent_returns_run_id(self):
        """Should return a run_id and 200 status."""
        response = client.post(
            "/api/run-agent",
            json={
                "repo_url": "https://github.com/test/repo",
                "team_name": "TestTeam",
                "leader_name": "TestLeader",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "run_id" in data
        assert len(data["run_id"]) > 0

    def test_run_agent_missing_fields(self):
        """Missing required fields should return 422."""
        response = client.post(
            "/api/run-agent",
            json={"repo_url": "https://github.com/test/repo"},
        )
        assert response.status_code == 422

    def test_run_agent_empty_body(self):
        """Empty body should return 422."""
        response = client.post("/api/run-agent", json={})
        assert response.status_code == 422


class TestStatusEndpoint:
    """Tests for GET /api/status/{run_id}."""

    def test_status_not_found(self):
        """Unknown run_id should return 404."""
        response = client.get("/api/status/nonexistent-run-id")
        assert response.status_code == 404

    def test_status_after_run(self):
        """After starting a run, status should be available."""
        run_response = client.post(
            "/api/run-agent",
            json={
                "repo_url": "https://github.com/test/repo",
                "team_name": "TestTeam",
                "leader_name": "TestLeader",
            },
        )
        run_id = run_response.json()["run_id"]

        status_response = client.get(f"/api/status/{run_id}")
        assert status_response.status_code == 200
        data = status_response.json()
        assert data["run_id"] == run_id
        assert "phase" in data
        assert "node_logs" in data


class TestResultsEndpoint:
    """Tests for GET /api/results/{run_id}."""

    def test_results_not_found(self):
        """Unknown run_id should return 404."""
        response = client.get("/api/results/nonexistent-run-id")
        assert response.status_code == 404
