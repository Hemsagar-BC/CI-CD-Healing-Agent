"""
FastAPI application entry point for the Autonomous CI/CD Healing Agent.
"""

from __future__ import annotations

import logging
import traceback

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.routes import router
from backend.config import settings
from backend.utils.logger import setup_logging

# ── Initialise logging ─────────────────────────────────────
setup_logging()
logger = logging.getLogger(__name__)

# ── Create FastAPI app ─────────────────────────────────────
app = FastAPI(
    title="CI/CD Healing Agent",
    description="Autonomous DevOps AI that detects, fixes, commits, and "
                "verifies CI/CD failures using a multi-agent LangGraph architecture.",
    version="1.0.0",
)

# ── Global exception handler ──────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch any unhandled exception and return a structured JSON error."""
    logger.error(
        "Unhandled exception on %s %s: %s\n%s",
        request.method,
        request.url.path,
        exc,
        traceback.format_exc(),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {exc}"},
    )

# ── CORS (allow React frontend) ───────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],         # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register API routes ───────────────────────────────────
app.include_router(router, prefix="/api")


@app.get("/health")
async def health_check():
    """Simple liveness probe."""
    return {"status": "ok"}


# ── Run with uvicorn when executed directly ───────────────
if __name__ == "__main__":
    import uvicorn

    logger.info(
        "Starting CI/CD Healing Agent on %s:%d",
        settings.API_HOST,
        settings.API_PORT,
    )
    uvicorn.run(
        "backend.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,
        reload_dirs=["backend"],
        reload_includes=["*.py"],
    )
