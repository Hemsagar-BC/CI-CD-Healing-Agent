"""
Results writer — serialises ResultsPayload to disk as results.json (PRD §10).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from backend.config import settings
from backend.models.schemas import ResultsPayload

logger = logging.getLogger(__name__)


def write_results(run_id: str, payload: ResultsPayload) -> Path:
    """Write results.json to the results directory. Returns the file path."""
    out_dir = settings.RESULTS_DIR / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "results.json"
    path.write_text(json.dumps(payload.model_dump(), indent=2, default=str))
    logger.info("Wrote results → %s", path)
    return path


def read_results(run_id: str) -> ResultsPayload | None:
    """Load results.json for a given run_id, or None if not yet produced."""
    path = settings.RESULTS_DIR / run_id / "results.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    return ResultsPayload(**data)
