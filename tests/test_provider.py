"""Tests for provider detection and LLM client factory in ad_check.provider."""

import pytest
from anthropic import Anthropic
from openai import OpenAI

from ad_check.provider import ConfigurationError, detect_provider, get_llm_client


class TestDetectProvider:
    def test_only_openai_key_returns_openai(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-openai-key")
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        assert detect_provider() == "openai"

    def test_only_anthropic_key_returns_anthropic(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
        assert detect_provider() == "anthropic"

    def test_both_keys_defaults_to_openai(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-openai-key")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
        assert detect_provider() == "openai"

    def test_no_keys_raises_configuration_error(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        with pytest.raises(ConfigurationError):
            detect_provider()

    def test_override_anthropic_with_both_keys(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-openai-key")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
        assert detect_provider(override="anthropic") == "anthropic"

    def test_override_openai_with_both_keys(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-openai-key")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
        assert detect_provider(override="openai") == "openai"


class TestGetLlmClient:
    def test_openai_returns_openai_instance(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-openai-key")
        client = get_llm_client("openai")
        assert isinstance(client, OpenAI)

    def test_anthropic_returns_anthropic_instance(self, monkeypatch):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
        client = get_llm_client("anthropic")
        assert isinstance(client, Anthropic)
