"""Tests for file-based AD extraction cache.

All OCR / LLM calls are mocked — no real network traffic occurs.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from ad_check.cache import (
    _cache_key,
    _read_cache,
    _write_cache,
    get_or_extract,
)
from ad_check.models import ADExtraction, MSNRange


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

_SAMPLE_PDF = b"%PDF-1.4 fake content for testing"
_PROVIDER = "openai"


@pytest.fixture
def sample_ad() -> ADExtraction:
    return ADExtraction(
        ad_number="2024-0123",
        title="Wing Spar Inspection",
        aircraft_types=["A320-214"],
        msn_ranges=[MSNRange(min=100, max=6000)],
    )


@pytest.fixture
def cache_dir(tmp_path: Path) -> Path:
    d = tmp_path / "cache"
    d.mkdir()
    return d


# ---------------------------------------------------------------------------
# _cache_key
# ---------------------------------------------------------------------------


def test_cache_key_deterministic() -> None:
    """Same bytes + provider → same key."""
    k1 = _cache_key(_SAMPLE_PDF, _PROVIDER)
    k2 = _cache_key(_SAMPLE_PDF, _PROVIDER)
    assert k1 == k2


def test_cache_key_differs_by_content() -> None:
    k1 = _cache_key(b"pdf-a", _PROVIDER)
    k2 = _cache_key(b"pdf-b", _PROVIDER)
    assert k1 != k2


def test_cache_key_differs_by_provider() -> None:
    k1 = _cache_key(_SAMPLE_PDF, "openai")
    k2 = _cache_key(_SAMPLE_PDF, "anthropic")
    assert k1 != k2


# ---------------------------------------------------------------------------
# _read_cache / _write_cache round-trip
# ---------------------------------------------------------------------------


def test_write_then_read(sample_ad: ADExtraction, cache_dir: Path) -> None:
    key = _cache_key(_SAMPLE_PDF, _PROVIDER)
    _write_cache(key, sample_ad, cache_dir)

    loaded = _read_cache(key, cache_dir)
    assert loaded is not None
    assert loaded.ad_number == sample_ad.ad_number
    assert loaded.aircraft_types == sample_ad.aircraft_types


def test_read_missing_returns_none(cache_dir: Path) -> None:
    result = _read_cache("nonexistent_key", cache_dir)
    assert result is None


def test_read_corrupt_json_returns_none(cache_dir: Path) -> None:
    key = "corrupt_key"
    path = cache_dir / f"{key}.json"
    path.write_text("{ not valid json !!!", encoding="utf-8")

    result = _read_cache(key, cache_dir)
    assert result is None


def test_read_invalid_schema_returns_none(cache_dir: Path) -> None:
    """JSON is valid but doesn't match ADExtraction schema."""
    key = "bad_schema"
    path = cache_dir / f"{key}.json"
    path.write_text('{"unknown_field": 42}', encoding="utf-8")

    # ADExtraction has all optional fields, so this actually parses fine.
    # Use a clearly invalid value to trigger validation error.
    path.write_text('{"msn_ranges": [{"min": 999, "max": 1}]}', encoding="utf-8")

    result = _read_cache(key, cache_dir)
    assert result is None


# ---------------------------------------------------------------------------
# _write_cache error resilience
# ---------------------------------------------------------------------------


def test_write_permission_error_is_nonfatal(
    sample_ad: ADExtraction, tmp_path: Path
) -> None:
    """Write failure must not raise — it's logged and silently skipped."""
    bad_dir = tmp_path / "no-create"
    bad_dir.mkdir()
    bad_dir.chmod(0o444)  # read-only

    key = _cache_key(_SAMPLE_PDF, _PROVIDER)
    # Should not raise.
    _write_cache(key, sample_ad, bad_dir)

    # Restore permissions for cleanup.
    bad_dir.chmod(0o755)


# ---------------------------------------------------------------------------
# get_or_extract (async, end-to-end)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cache_miss_calls_pipeline(
    sample_ad: ADExtraction, cache_dir: Path
) -> None:
    """On a miss, OCR + parser must be called and result cached."""
    with (
        patch("ad_check.cache.extract_text", new_callable=AsyncMock) as mock_ocr,
        patch("ad_check.cache.extract_ad_data", new_callable=AsyncMock) as mock_parse,
    ):
        mock_ocr.return_value = "raw ocr text"
        mock_parse.return_value = sample_ad

        ad, hit = await get_or_extract(
            _SAMPLE_PDF, "/tmp/fake.pdf", _PROVIDER, cache_dir=cache_dir
        )

    assert hit is False
    assert ad.ad_number == "2024-0123"
    mock_ocr.assert_awaited_once()
    mock_parse.assert_awaited_once()

    # Verify the result was persisted.
    key = _cache_key(_SAMPLE_PDF, _PROVIDER)
    assert _read_cache(key, cache_dir) is not None


@pytest.mark.asyncio
async def test_cache_hit_skips_pipeline(
    sample_ad: ADExtraction, cache_dir: Path
) -> None:
    """On a hit, OCR + parser must NOT be called."""
    # Pre-populate cache.
    key = _cache_key(_SAMPLE_PDF, _PROVIDER)
    _write_cache(key, sample_ad, cache_dir)

    with (
        patch("ad_check.cache.extract_text", new_callable=AsyncMock) as mock_ocr,
        patch("ad_check.cache.extract_ad_data", new_callable=AsyncMock) as mock_parse,
    ):
        ad, hit = await get_or_extract(
            _SAMPLE_PDF, "/tmp/fake.pdf", _PROVIDER, cache_dir=cache_dir
        )

    assert hit is True
    assert ad.ad_number == "2024-0123"
    mock_ocr.assert_not_awaited()
    mock_parse.assert_not_awaited()


@pytest.mark.asyncio
async def test_corrupt_cache_falls_through(
    sample_ad: ADExtraction, cache_dir: Path
) -> None:
    """A corrupt cache file should be treated as a miss."""
    key = _cache_key(_SAMPLE_PDF, _PROVIDER)
    path = cache_dir / f"{key}.json"
    path.write_text("BROKEN", encoding="utf-8")

    with (
        patch("ad_check.cache.extract_text", new_callable=AsyncMock) as mock_ocr,
        patch("ad_check.cache.extract_ad_data", new_callable=AsyncMock) as mock_parse,
    ):
        mock_ocr.return_value = "text"
        mock_parse.return_value = sample_ad

        ad, hit = await get_or_extract(
            _SAMPLE_PDF, "/tmp/fake.pdf", _PROVIDER, cache_dir=cache_dir
        )

    assert hit is False
    mock_ocr.assert_awaited_once()
    mock_parse.assert_awaited_once()
