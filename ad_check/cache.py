"""File-based cache for AD extraction results.

Caches the combined OCR + LLM parsing output (``ADExtraction``) on disk so
that re-submitting the same PDF skips both expensive steps.  The deterministic
matcher still runs fresh each time because it depends on fleet input.

Cache key: ``sha256(pdf_bytes)_{provider}.json``
Storage:   One JSON file per entry in ``~/.ad-check-cache/`` (configurable via
           ``AD_CHECK_CACHE_DIR``).
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import tempfile
from pathlib import Path

from pydantic import ValidationError

from ad_check.models import ADExtraction
from ad_check.ocr import EmptyExtractionError, OCRExtractionError, extract_text
from ad_check.parser import LLMRefusalError, extract_ad_data

logger = logging.getLogger(__name__)

_ENV_CACHE_DIR = "AD_CHECK_CACHE_DIR"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _default_cache_dir() -> Path:
    """Return the cache directory, respecting ``AD_CHECK_CACHE_DIR``."""
    env = os.environ.get(_ENV_CACHE_DIR)
    if env:
        return Path(env)
    return Path.home() / ".ad-check-cache"


def _cache_key(pdf_bytes: bytes, provider: str) -> str:
    """Compute a deterministic cache key from PDF content and provider."""
    digest = hashlib.sha256(pdf_bytes).hexdigest()
    return f"{digest}_{provider}"


def _cache_path(key: str, cache_dir: Path) -> Path:
    return cache_dir / f"{key}.json"


def _read_cache(key: str, cache_dir: Path) -> ADExtraction | None:
    """Try to read a cached ``ADExtraction``.  Returns ``None`` on any error."""
    path = _cache_path(key, cache_dir)
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as exc:
        logger.warning("Cache read failed for %s: %s", path, exc)
        return None

    try:
        return ADExtraction.model_validate_json(raw)
    except (ValidationError, ValueError) as exc:
        logger.warning("Corrupt cache entry %s, treating as miss: %s", path, exc)
        return None


def _write_cache(key: str, ad: ADExtraction, cache_dir: Path) -> None:
    """Persist *ad* to the cache.  Non-fatal on any OS error."""
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        logger.warning("Cannot create cache dir %s: %s", cache_dir, exc)
        return

    path = _cache_path(key, cache_dir)
    tmp: str | None = None
    replaced = False
    try:
        # Atomic write: temp file + rename avoids torn reads.
        fd, tmp = tempfile.mkstemp(dir=cache_dir, suffix=".tmp")
        try:
            os.write(fd, ad.model_dump_json().encode("utf-8"))
        finally:
            os.close(fd)
        os.replace(tmp, path)
        replaced = True
    except Exception as exc:
        logger.warning("Cache write failed for %s: %s", path, exc)
    finally:
        if not replaced and tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def get_or_extract(
    pdf_bytes: bytes,
    pdf_path: str,
    provider: str,
    *,
    cache_dir: Path | None = None,
) -> tuple[ADExtraction, bool]:
    """Return a cached ``ADExtraction`` or run OCR + LLM parsing.

    Parameters
    ----------
    pdf_bytes:
        Raw bytes of the PDF (used to compute the cache key).
    pdf_path:
        Path to a temp file containing the same PDF (needed by py-zerox).
    provider:
        ``"openai"`` or ``"anthropic"``.
    cache_dir:
        Override the default cache directory.

    Returns
    -------
    tuple[ADExtraction, bool]
        ``(extraction, cache_hit)``

    Raises
    ------
    OCRExtractionError, EmptyExtractionError, LLMRefusalError
        Propagated from the OCR / parser on a cache miss.
    """
    resolved_dir = cache_dir or _default_cache_dir()
    key = _cache_key(pdf_bytes, provider)

    cached = _read_cache(key, resolved_dir)
    if cached is not None:
        logger.info("Cache hit for %s", key)
        return cached, True

    # Cache miss — run the full pipeline.
    text = await extract_text(pdf_path, provider=provider)
    ad = await extract_ad_data(text, provider=provider)

    _write_cache(key, ad, resolved_dir)
    return ad, False


def get_or_extract_sync(
    pdf_bytes: bytes,
    pdf_path: str,
    provider: str,
    *,
    cache_dir: Path | None = None,
) -> tuple[ADExtraction, bool]:
    """Synchronous wrapper around :func:`get_or_extract`.

    Uses :func:`asyncio.run`.  Do not call from inside an already-running
    event loop; use :func:`get_or_extract` directly in that case.
    """
    return asyncio.run(
        get_or_extract(pdf_bytes, pdf_path, provider, cache_dir=cache_dir)
    )
