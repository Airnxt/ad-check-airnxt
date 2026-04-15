"""POST /api/v1/check — run the full AD applicability pipeline."""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Form, Header, HTTPException, UploadFile

from ad_check.cache import get_or_extract
from ad_check.matcher import check_applicability
from ad_check.models import ADCheckResult, FleetInput
from ad_check.ocr import EmptyExtractionError, OCRExtractionError
from ad_check.parser import LLMRefusalError
from ad_check.provider import ConfigurationError, detect_provider

from .register import get_current_user, get_checks_remaining, record_check

logger = logging.getLogger(__name__)

router = APIRouter()

_VALID_PROVIDERS = {"auto", "openai", "anthropic"}
_MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB — matches ad_check/ocr.py limit


def _parse_msns(raw: str) -> list[int]:
    """Parse comma-separated MSN string into a list of positive ints."""
    tokens = [t.strip() for t in raw.split(",") if t.strip()]
    if not tokens:
        raise ValueError("At least one MSN is required.")
    results: list[int] = []
    for t in tokens:
        try:
            val = int(t)
        except ValueError:
            raise ValueError(f"Invalid MSN '{t}' — must be an integer.") from None
        if val <= 0:
            raise ValueError(f"Invalid MSN '{t}' — must be a positive integer.")
        results.append(val)
    return results


@router.post("/check", response_model=ADCheckResult)
async def run_check(
    pdf: UploadFile,
    aircraft_type: str = Form(...),
    msns: str = Form(...),
    provider: str = Form("auto"),
    authorization: str = Header(...),
) -> ADCheckResult:
    """Upload an EASA AD PDF and check applicability against a fleet."""
    # Auth + rate limit
    user = await get_current_user(authorization)
    _, checks_remaining = await get_checks_remaining(user["id"])
    if checks_remaining <= 0:
        raise HTTPException(
            status_code=429,
            detail="Daily limit reached (10 checks). Try again tomorrow.",
        )

    # Validate inputs
    if not pdf.filename or not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    if provider not in _VALID_PROVIDERS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid provider '{provider}'. Must be one of: {', '.join(sorted(_VALID_PROVIDERS))}",
        )

    try:
        msn_list = _parse_msns(msns)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    provider_override = None if provider == "auto" else provider

    # Save upload to temp file for py-zerox
    suffix = Path(pdf.filename).suffix or ".pdf"
    tmp = None
    try:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        content = await pdf.read()

        if len(content) > _MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=400,
                detail=f"File too large ({len(content) / (1024*1024):.1f} MB). Maximum is 50 MB.",
            )

        tmp.write(content)
        tmp.flush()
        tmp.close()

        # Detect provider
        try:
            resolved = detect_provider(provider_override)
        except ConfigurationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        # OCR + LLM extraction (cached by PDF content hash + provider)
        try:
            ad, cache_hit = await get_or_extract(content, tmp.name, resolved)
        except (OCRExtractionError, EmptyExtractionError, LLMRefusalError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        # Deterministic matching (sync, fast)
        fleet = FleetInput(aircraft_type=aircraft_type.strip(), msns=msn_list)
        results = check_applicability(ad, fleet)

        # Record the check for rate limiting
        await record_check(user["id"])

        return ADCheckResult(ad=ad, results=results, cache_hit=cache_hit)

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error during AD check")
        raise HTTPException(
            status_code=500, detail="An internal error occurred. Please try again."
        ) from exc
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp.name)
            except OSError:
                pass
