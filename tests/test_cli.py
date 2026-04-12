"""Tests for the CLI entrypoint in cli.py."""

import json
import logging
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from ad_check.models import ADCheckResult, ADExtraction, FleetInput, MSNRange, MSNResult, Verdict
from ad_check.provider import ConfigurationError
from cli import main


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_applicable_result() -> ADCheckResult:
    ad = ADExtraction(
        ad_number="2024-0123",
        title="Wing Spar Inspection",
        aircraft_types=["A320-214"],
        msn_ranges=[MSNRange(min=100, max=6000)],
    )
    results = [
        MSNResult(
            msn=1234,
            verdict=Verdict.APPLICABLE,
            confidence=0.95,
            reasoning="MSN 1234 falls within the AD's affected range/list",
        )
    ]
    return ADCheckResult(ad=ad, results=results)


def _make_inconclusive_result() -> ADCheckResult:
    ad = ADExtraction(
        ad_number="2024-0123",
        title="Wing Spar Inspection",
        aircraft_types=["A320-214"],
        msn_ranges=[MSNRange(min=100, max=6000)],
        effectivity_conditions=["mod 12345 not embodied"],
    )
    results = [
        MSNResult(
            msn=1234,
            verdict=Verdict.INCONCLUSIVE,
            confidence=0.60,
            reasoning="MSN 1234 is within AD scope but applicability depends on conditions",
        )
    ]
    return ADCheckResult(ad=ad, results=results)


_COMMON_ARGS = [
    "--pdf", "test.pdf",
    "--type", "A320-214",
    "--msn", "1234",
]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestCLIExitCodes:
    def test_exit_code_0_on_success(self):
        runner = CliRunner()
        applicable_result = _make_applicable_result()

        with patch("cli.detect_provider", return_value="openai"), \
             patch("cli.extract_text_sync", return_value="raw AD text"), \
             patch("cli.extract_ad_data_sync", return_value=applicable_result.ad), \
             patch("cli.check_applicability", return_value=applicable_result.results):
            result = runner.invoke(main, _COMMON_ARGS)

        assert result.exit_code == 0

    def test_exit_code_1_on_configuration_error(self):
        runner = CliRunner()

        with patch("cli.detect_provider", side_effect=ConfigurationError("No API key")):
            result = runner.invoke(main, _COMMON_ARGS)

        assert result.exit_code == 1

    def test_exit_code_2_when_all_inconclusive(self):
        runner = CliRunner()
        inconclusive_result = _make_inconclusive_result()

        with patch("cli.detect_provider", return_value="openai"), \
             patch("cli.extract_text_sync", return_value="raw AD text"), \
             patch("cli.extract_ad_data_sync", return_value=inconclusive_result.ad), \
             patch("cli.check_applicability", return_value=inconclusive_result.results):
            result = runner.invoke(main, _COMMON_ARGS)

        assert result.exit_code == 2


class TestCLIJsonOutput:
    def test_json_flag_produces_valid_json_on_success(self):
        runner = CliRunner()
        applicable_result = _make_applicable_result()

        with patch("cli.detect_provider", return_value="openai"), \
             patch("cli.extract_text_sync", return_value="raw AD text"), \
             patch("cli.extract_ad_data_sync", return_value=applicable_result.ad), \
             patch("cli.check_applicability", return_value=applicable_result.results):
            result = runner.invoke(main, _COMMON_ARGS + ["--json"])

        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert "ad" in parsed
        assert "results" in parsed
        assert parsed["results"][0]["verdict"] == "APPLICABLE"

    def test_json_flag_produces_valid_json_on_error(self):
        runner = CliRunner()

        with patch("cli.detect_provider", side_effect=ConfigurationError("No API key")):
            result = runner.invoke(main, _COMMON_ARGS + ["--json"])

        # Error JSON is written to stderr, exit code is 1.
        assert result.exit_code == 1
        # The runner mixes stderr into output when mix_stderr=True (default).
        # Parse from the combined output.
        parsed = json.loads(result.output)
        assert "error" in parsed


class TestCLIVerboseFlag:
    def test_verbose_flag_sets_debug_logging(self):
        """Verify --verbose causes logging.basicConfig to be called with DEBUG level."""
        runner = CliRunner()
        applicable_result = _make_applicable_result()

        with patch("cli.detect_provider", return_value="openai"), \
             patch("cli.extract_text_sync", return_value="raw AD text"), \
             patch("cli.extract_ad_data_sync", return_value=applicable_result.ad), \
             patch("cli.check_applicability", return_value=applicable_result.results), \
             patch("cli.logging.basicConfig") as mock_basic_config:
            result = runner.invoke(main, _COMMON_ARGS + ["--verbose"])

        assert result.exit_code == 0
        mock_basic_config.assert_called_once()
        call_kwargs = mock_basic_config.call_args
        # logging.DEBUG == 10
        assert call_kwargs.kwargs.get("level") == logging.DEBUG
