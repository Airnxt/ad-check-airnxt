"""LLM-based structured extraction of EASA AD data from raw OCR text."""

import asyncio
import json
import re

from .models import ADExtraction
from .provider import ConfigurationError, get_async_llm_client

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_OPENAI_MODEL = "gpt-4o"
_ANTHROPIC_MODEL = "claude-sonnet-4-20250514"

_REFUSAL_PATTERNS = (
    "I cannot",
    "I'm unable",
    "I am unable",
    "I apologize",
    "I'm sorry",
    "I am sorry",
)

_EXTRACTION_PROMPT_TEMPLATE = """\
You are an aviation airworthiness specialist. Extract structured data from this EASA Airworthiness Directive text.

Return a JSON object matching this exact schema:
{schema}

Key rules:
- MSN ranges: parse "MSN 0001 through 4999" as {{"min": 1, "max": 4999}}
- MSN lists: when specific MSNs are enumerated, include in msn_list as integers
- effectivity_conditions: capture ALL conditions beyond MSN (mod status, engine type, production date)
- supersedes: list any AD numbers this AD supersedes or references
- aircraft_types: include all aircraft type designations mentioned
- If a field is ambiguous or not explicitly stated, set to null and explain in notes
- Return ONLY the JSON object, no additional text\
"""


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class LLMRefusalError(Exception):
    """Raised when the LLM refuses to process the AD text."""


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _build_system_prompt() -> str:
    """Inject the live ADExtraction JSON schema into the prompt template."""
    schema = json.dumps(ADExtraction.model_json_schema(), indent=2)
    return _EXTRACTION_PROMPT_TEMPLATE.format(schema=schema)


def _detect_refusal(text: str) -> bool:
    """Return True if *text* contains a known refusal pattern."""
    for pattern in _REFUSAL_PATTERNS:
        if pattern.lower() in text.lower():
            return True
    return False


def _parse_json_response(raw: str) -> ADExtraction:
    """Parse *raw* JSON string into an :class:`ADExtraction` instance.

    Strips markdown code fences if present before parsing.
    """
    # Strip ```json ... ``` or ``` ... ``` fences.
    cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`").strip()
    data = json.loads(cleaned)
    return ADExtraction.model_validate(data)


async def _call_openai(text: str) -> str:
    """Make a single OpenAI chat completion call and return the raw content."""
    client = get_async_llm_client("openai")
    # Import here to satisfy the type checker — client is AsyncOpenAI.
    from openai import AsyncOpenAI  # noqa: PLC0415

    assert isinstance(client, AsyncOpenAI)

    system_prompt = _build_system_prompt()
    response = await client.chat.completions.create(
        model=_OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
    )
    return response.choices[0].message.content or ""


async def _call_anthropic(text: str) -> str:
    """Make a single Anthropic messages call and return the raw content."""
    client = get_async_llm_client("anthropic")
    from anthropic import AsyncAnthropic  # noqa: PLC0415

    assert isinstance(client, AsyncAnthropic)

    system_prompt = _build_system_prompt()
    response = await client.messages.create(
        model=_ANTHROPIC_MODEL,
        max_tokens=4096,
        system=system_prompt,
        messages=[
            {"role": "user", "content": text},
        ],
    )
    # response.content is a list of content blocks; grab the first text block.
    for block in response.content:
        if hasattr(block, "text"):
            return block.text
    return ""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def extract_ad_data(text: str, provider: str = "openai") -> ADExtraction:
    """Extract structured AD fields from raw OCR *text* using an LLM.

    Parameters
    ----------
    text:
        Raw Markdown / plain text from OCR.
    provider:
        ``"openai"`` or ``"anthropic"``.

    Returns
    -------
    ADExtraction
        Validated Pydantic model with all extractable fields populated.

    Raises
    ------
    LLMRefusalError
        When the LLM refuses to process the content.
    ValueError
        When the LLM returns invalid JSON after one retry.
    ConfigurationError
        When an unsupported provider is supplied.
    """
    if provider not in ("openai", "anthropic"):
        raise ConfigurationError(f"Unsupported provider: '{provider}'")

    async def _attempt() -> str:
        if provider == "openai":
            return await _call_openai(text)
        return await _call_anthropic(text)

    # First attempt.
    raw = await _attempt()

    if _detect_refusal(raw):
        raise LLMRefusalError(
            f"The LLM refused to process the AD text. Response: {raw[:200]}"
        )

    # Try to parse; retry once on JSON failure.
    try:
        return _parse_json_response(raw)
    except (json.JSONDecodeError, ValueError):
        # Single retry.
        raw = await _attempt()

        if _detect_refusal(raw):
            raise LLMRefusalError(
                f"The LLM refused to process the AD text on retry. Response: {raw[:200]}"
            )

        return _parse_json_response(raw)


def extract_ad_data_sync(text: str, provider: str = "openai") -> ADExtraction:
    """Synchronous wrapper around :func:`extract_ad_data`.

    Runs the async function via :func:`asyncio.run`.  Do not call from inside
    an already-running event loop; use :func:`extract_ad_data` directly there.
    """
    return asyncio.run(extract_ad_data(text, provider=provider))
