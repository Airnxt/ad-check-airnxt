"""Shared provider detection and LLM client factory."""

import os

from dotenv import load_dotenv

load_dotenv()

from anthropic import Anthropic, AsyncAnthropic
from openai import AsyncOpenAI, OpenAI


class ConfigurationError(Exception):
    """Raised when API keys or provider configuration is missing or invalid."""


def detect_provider(override: str | None = None) -> str:
    """Return the active LLM provider name.

    Priority order:
    1. ``override`` if it is a recognised provider name.
    2. ``OPENAI_API_KEY`` environment variable.
    3. ``ANTHROPIC_API_KEY`` environment variable.

    Raises :class:`ConfigurationError` when no API key is found.
    """
    if override and override in ("openai", "anthropic"):
        return override

    has_openai = bool(os.environ.get("OPENAI_API_KEY"))
    has_anthropic = bool(os.environ.get("ANTHROPIC_API_KEY"))

    if has_openai:
        return "openai"
    if has_anthropic:
        return "anthropic"

    raise ConfigurationError(
        "No API key found. Set OPENAI_API_KEY or ANTHROPIC_API_KEY environment variable."
    )


def get_llm_client(provider: str) -> OpenAI | Anthropic:
    """Return a synchronous LLM client for *provider*."""
    if provider == "openai":
        return OpenAI()
    if provider == "anthropic":
        return Anthropic()
    raise ConfigurationError(f"Unknown provider: {provider}")


def get_async_llm_client(provider: str) -> AsyncOpenAI | AsyncAnthropic:
    """Return an asynchronous LLM client for *provider*."""
    if provider == "openai":
        return AsyncOpenAI()
    if provider == "anthropic":
        return AsyncAnthropic()
    raise ConfigurationError(f"Unknown provider: {provider}")
