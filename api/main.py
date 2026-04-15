"""FastAPI application for AD Check by AirNxt."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import check

logger = logging.getLogger(__name__)

app = FastAPI(
    title="AD Check API",
    description="Check if an EASA Airworthiness Directive applies to your aircraft fleet.",
    version="0.1.0",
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


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
