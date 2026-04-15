"""FastAPI application for AD Check by AirNxt."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import check_db_health, close_pool, init_pool
from .routers import check
from .routers import register

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage DB connection pool lifecycle."""
    await init_pool()
    yield
    await close_pool()


app = FastAPI(
    title="AD Check API",
    description="Check if an EASA Airworthiness Directive applies to your aircraft fleet.",
    version="0.1.0",
    lifespan=lifespan,
)

# Permissive CORS for local and self-hosted deployments.
# Restrict allow_origins in production if serving from a known domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(check.router, prefix="/api/v1")
app.include_router(register.router, prefix="/api/v1")


@app.get("/")
async def root() -> dict[str, str]:
    """Root handler for GKE load balancer health checks."""
    return {"status": "ok"}


@app.get("/api/health")
async def health() -> dict[str, str]:
    db_ok = await check_db_health()
    return {
        "status": "ok" if db_ok else "degraded",
        "db": "connected" if db_ok else "unreachable",
    }
