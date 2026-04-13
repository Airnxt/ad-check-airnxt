"""POST /api/v1/check — run the full AD applicability pipeline."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Form, HTTPException, UploadFile

from ad_check.matcher import check_applicability
from ad_check.models import ADCheckResult, FleetInput
from ad_check.ocr import EmptyExtractionError, OCRExtractionError, extract_text
from ad_check.parser import LLMRefusalError, extract_ad_data
from ad_check.provider import ConfigurationError, detect_provider

router = APIRouter()


def _parse_msns(raw: str) -> list[int]:
    """Parse comma-separated MSN string into a list of ints."""
    tokens = [t.strip() for t in raw.split(",") if t.strip()]
    if not tokens:
        raise ValueError("At least one MSN is required.")
    results: list[int] = []
    for t in tokens:
        try:
            results.append(int(t))
        except ValueError:
            raise ValueError(f"Invalid MSN '{t}' — must be an integer.") from None
    return results


@router.post("/check", response_model=ADCheckResult)
async def run_check(
    pdf: UploadFile,
    aircraft_type: str = Form(...),
    msns: str = Form(...),
    provider: str = Form("auto"),
) -> ADCheckResult:
    """Upload an EASA AD PDF and check applicability against a fleet."""
    # Validate inputs
    if not pdf.filename or not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    try:
        msn_list = _parse_msns(msns)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    provider_override = None if provider == "auto" else provider

    # Save upload to temp file for py-zerox
    suffix = Path(pdf.filename).suffix or ".pdf"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        content = await pdf.read()
        tmp.write(content)
        tmp.flush()
        tmp.close()

        # Detect provider
        try:
            resolved = detect_provider(provider_override)
        except ConfigurationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        # OCR extraction (native async)
        try:
            text = await extract_text(tmp.name, provider=resolved)
        except (OCRExtractionError, EmptyExtractionError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        # LLM structured extraction (native async)
        try:
            ad = await extract_ad_data(text, provider=resolved)
        except LLMRefusalError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        # Deterministic matching (sync, fast)
        fleet = FleetInput(aircraft_type=aircraft_type.strip(), msns=msn_list)
        results = check_applicability(ad, fleet)

        return ADCheckResult(ad=ad, results=results)

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"An unexpected error occurred: {exc}"
        ) from exc
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass
