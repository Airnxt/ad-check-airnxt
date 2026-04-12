"""Async OCR wrapper around py-zerox for extracting text from AD PDFs."""

import asyncio
import os
from pathlib import Path

try:
    from pyzerox import zerox
except AttributeError as _imp_err:
    # litellm's aiohttp_transport.py references aiohttp.ConnectionTimeoutError
    # which requires aiohttp >= 3.9.0.  Surface a clear message instead of a
    # cryptic AttributeError at import time.
    raise ImportError(
        "py-zerox failed to import due to an aiohttp version conflict. "
        "Please upgrade aiohttp: pip install 'aiohttp>=3.9.0'"
    ) from _imp_err

_MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

# Map provider name to the LiteLLM model string expected by py-zerox.
# Anthropic models go through LiteLLM and must use the provider prefix.
_PROVIDER_MODEL: dict[str, str] = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-sonnet-20241022",
}


class OCRExtractionError(Exception):
    """Raised when py-zerox fails to process the PDF."""


class EmptyExtractionError(Exception):
    """Raised when py-zerox returns no page content."""


def _resolve_model(provider: str) -> str:
    """Return the LiteLLM model string for *provider*."""
    model = _PROVIDER_MODEL.get(provider)
    if model is None:
        raise OCRExtractionError(
            f"Unsupported provider for OCR: '{provider}'. "
            f"Choose one of: {list(_PROVIDER_MODEL)}"
        )
    return model


def _validate_pdf(pdf_path: str) -> None:
    """Raise descriptive errors when the file cannot be processed."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if not path.is_file():
        raise OCRExtractionError(f"Path is not a file: {pdf_path}")
    size = path.stat().st_size
    if size > _MAX_FILE_SIZE_BYTES:
        mb = size / (1024 * 1024)
        raise OCRExtractionError(
            f"File is too large ({mb:.1f} MB). Maximum allowed size is 50 MB."
        )


def _pages_to_text(result: object) -> str:
    """Join all page content from a ZeroxOutput into a single string."""
    pages = getattr(result, "pages", [])
    if not pages:
        return ""
    parts: list[str] = []
    for page in pages:
        content = getattr(page, "content", "")
        if content and content.strip():
            parts.append(content.strip())
    return "\n\n".join(parts)


async def extract_text(pdf_path: str, provider: str = "openai") -> str:
    """Extract all text from *pdf_path* using py-zerox.

    Parameters
    ----------
    pdf_path:
        Absolute or relative path to the PDF file.
    provider:
        ``"openai"`` or ``"anthropic"``.  The correct model is selected
        automatically.

    Returns
    -------
    str
        Concatenated Markdown text from all pages.

    Raises
    ------
    FileNotFoundError
        If *pdf_path* does not exist.
    OCRExtractionError
        On unexpected py-zerox failures or unsupported provider.
    EmptyExtractionError
        When py-zerox returns no usable content.
    """
    _validate_pdf(pdf_path)
    model = _resolve_model(provider)

    async def _run() -> str:
        result = await zerox(file_path=pdf_path, model=model)
        return _pages_to_text(result)

    # First attempt.
    try:
        text = await _run()
    except (TimeoutError, asyncio.TimeoutError):
        # Retry once on timeout.
        try:
            text = await _run()
        except Exception as exc:
            raise OCRExtractionError(
                f"OCR timed out twice for '{pdf_path}': {exc}"
            ) from exc
    except Exception as exc:
        raise OCRExtractionError(
            f"py-zerox failed to process '{pdf_path}': {exc}"
        ) from exc

    if not text or not text.strip():
        raise EmptyExtractionError(
            f"py-zerox returned no content for '{pdf_path}'. "
            "The PDF may be empty, corrupted, or image-only without OCR support."
        )

    return text


def extract_text_sync(pdf_path: str, provider: str = "openai") -> str:
    """Synchronous wrapper around :func:`extract_text`.

    Runs the async function via :func:`asyncio.run`.  Do not call this from
    inside an already-running event loop; use :func:`extract_text` directly in
    that case.
    """
    return asyncio.run(extract_text(pdf_path, provider=provider))
