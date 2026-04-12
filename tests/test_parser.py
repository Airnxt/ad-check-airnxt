"""Tests for LLM response parsing in ad_check.parser.

All LLM API calls are mocked — no real network traffic occurs.
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from ad_check.models import ADExtraction
from ad_check.parser import LLMRefusalError, extract_ad_data


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_VALID_AD_JSON = json.dumps(
    {
        "ad_number": "2024-0123",
        "title": "Wing Spar Inspection",
        "type_certificate_holder": None,
        "aircraft_types": ["A320-214"],
        "type_designations": [],
        "msn_ranges": [{"min": 100, "max": 6000}],
        "msn_list": [],
        "effectivity_conditions": [],
        "required_action": None,
        "compliance_deadline": None,
        "supersedes": [],
        "notes": None,
    }
)


def _make_openai_response(content: str) -> MagicMock:
    """Build a mock that looks like an OpenAI chat completion response."""
    message = MagicMock()
    message.content = content
    choice = MagicMock()
    choice.message = message
    response = MagicMock()
    response.choices = [choice]
    return response


def _make_anthropic_response(content: str) -> MagicMock:
    """Build a mock that looks like an Anthropic messages response."""
    block = MagicMock()
    block.text = content
    response = MagicMock()
    response.content = [block]
    return response


# ---------------------------------------------------------------------------
# OpenAI provider tests
# ---------------------------------------------------------------------------


class TestParserOpenAI:
    @pytest.mark.asyncio
    async def test_valid_json_response_parses_correctly(self):
        mock_client = AsyncMock()
        mock_client.chat.completions.create.return_value = _make_openai_response(
            _VALID_AD_JSON
        )

        with patch("ad_check.parser.get_async_llm_client", return_value=mock_client), \
             patch("ad_check.parser.AsyncOpenAI", create=True), \
             patch("openai.AsyncOpenAI", mock_client.__class__):
            # Patch isinstance check inside _call_openai
            with patch("ad_check.parser._call_openai", new_callable=AsyncMock) as mock_call:
                mock_call.return_value = _VALID_AD_JSON
                result = await extract_ad_data("some raw AD text", provider="openai")

        assert isinstance(result, ADExtraction)
        assert result.ad_number == "2024-0123"
        assert result.title == "Wing Spar Inspection"
        assert result.aircraft_types == ["A320-214"]
        assert len(result.msn_ranges) == 1
        assert result.msn_ranges[0].min == 100
        assert result.msn_ranges[0].max == 6000

    @pytest.mark.asyncio
    async def test_malformed_json_retries_then_raises(self):
        """First call: bad JSON. Second call (retry): still bad → ValueError."""
        with patch("ad_check.parser._call_openai", new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "not valid json {"
            with pytest.raises((ValueError, Exception)):
                await extract_ad_data("some AD text", provider="openai")
        # Expect exactly 2 calls (first attempt + one retry).
        assert mock_call.call_count == 2

    @pytest.mark.asyncio
    async def test_empty_string_response_retries_then_raises(self):
        """Empty response triggers JSON decode error → retry → still fails."""
        with patch("ad_check.parser._call_openai", new_callable=AsyncMock) as mock_call:
            mock_call.return_value = ""
            with pytest.raises((ValueError, Exception)):
                await extract_ad_data("some AD text", provider="openai")
        assert mock_call.call_count == 2

    @pytest.mark.asyncio
    async def test_llm_refusal_raises_llm_refusal_error(self):
        """LLM response containing a refusal pattern raises LLMRefusalError."""
        with patch("ad_check.parser._call_openai", new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "I cannot process this type of aviation document."
            with pytest.raises(LLMRefusalError):
                await extract_ad_data("some AD text", provider="openai")
        # Refusal on first attempt — should NOT retry.
        assert mock_call.call_count == 1

    @pytest.mark.asyncio
    async def test_truncated_json_retries_then_raises(self):
        """Partial/truncated JSON triggers retry; second truncated → raises."""
        truncated = '{"ad_number": "2024-0123", "title": "Wing Spar'
        with patch("ad_check.parser._call_openai", new_callable=AsyncMock) as mock_call:
            mock_call.return_value = truncated
            with pytest.raises((ValueError, Exception)):
                await extract_ad_data("some AD text", provider="openai")
        assert mock_call.call_count == 2


# ---------------------------------------------------------------------------
# Anthropic provider tests
# ---------------------------------------------------------------------------


class TestParserAnthropic:
    @pytest.mark.asyncio
    async def test_valid_json_response_parses_correctly(self):
        with patch("ad_check.parser._call_anthropic", new_callable=AsyncMock) as mock_call:
            mock_call.return_value = _VALID_AD_JSON
            result = await extract_ad_data("some raw AD text", provider="anthropic")

        assert isinstance(result, ADExtraction)
        assert result.ad_number == "2024-0123"
        assert result.aircraft_types == ["A320-214"]

    @pytest.mark.asyncio
    async def test_malformed_json_retries_then_raises(self):
        with patch("ad_check.parser._call_anthropic", new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "not valid json {"
            with pytest.raises((ValueError, Exception)):
                await extract_ad_data("some AD text", provider="anthropic")
        assert mock_call.call_count == 2

    @pytest.mark.asyncio
    async def test_llm_refusal_raises_llm_refusal_error(self):
        with patch("ad_check.parser._call_anthropic", new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "I'm sorry, I cannot help with that request."
            with pytest.raises(LLMRefusalError):
                await extract_ad_data("some AD text", provider="anthropic")
        assert mock_call.call_count == 1

    @pytest.mark.asyncio
    async def test_empty_string_response_retries_then_raises(self):
        with patch("ad_check.parser._call_anthropic", new_callable=AsyncMock) as mock_call:
            mock_call.return_value = ""
            with pytest.raises((ValueError, Exception)):
                await extract_ad_data("some AD text", provider="anthropic")
        assert mock_call.call_count == 2
