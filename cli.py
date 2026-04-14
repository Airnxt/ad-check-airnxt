"""CLI entrypoint for AD Check by AirNxt."""

import json
import logging
import sys
from pathlib import Path

import click

from ad_check.cache import get_or_extract_sync
from ad_check.matcher import check_applicability
from ad_check.models import ADCheckResult, FleetInput, Verdict
from ad_check.ocr import extract_text_sync
from ad_check.parser import extract_ad_data_sync
from ad_check.provider import ConfigurationError, detect_provider

_VERDICT_COLORS: dict[Verdict, str] = {
    Verdict.APPLICABLE: "green",
    Verdict.NOT_APPLICABLE: "red",
    Verdict.INCONCLUSIVE: "yellow",
}


def _format_msn_ranges(ad_data) -> str:
    """Return a compact string describing the AD's MSN scope."""
    parts: list[str] = []
    for r in ad_data.msn_ranges:
        parts.append(f"{r.min:04d}-{r.max:04d}")
    for msn in ad_data.msn_list:
        parts.append(str(msn))
    return ", ".join(parts) if parts else "all MSNs"


def _print_human(result: ADCheckResult) -> None:
    """Render the result in human-readable format to stdout."""
    ad = result.ad

    click.echo("AD Check by AirNxt")
    click.echo("==================")
    click.echo()

    ad_number = ad.ad_number or "Unknown AD"
    title = ad.title or "No title"
    click.echo(f"AD {ad_number}: {title}")

    type_str = ", ".join(ad.aircraft_types) if ad.aircraft_types else "Unknown type"
    msn_scope = _format_msn_ranges(ad)
    click.echo(f"Applicability: {type_str}, MSN {msn_scope}")
    click.echo()

    for msn_result in result.results:
        verdict = msn_result.verdict
        color = _VERDICT_COLORS[verdict]
        confidence_pct = int(round(msn_result.confidence * 100))

        verdict_str = click.style(f"{verdict.value} ({confidence_pct}%)", fg=color)
        click.echo(
            f"MSN {msn_result.msn} \u2192 {verdict_str} \u2014 {msn_result.reasoning}"
        )

    click.echo()
    click.echo("Powered by AirNxt | airnxt.ai")


def _exit_code(result: ADCheckResult) -> int:
    """Determine the exit code from results: 0=success, 2=all INCONCLUSIVE."""
    verdicts = {r.verdict for r in result.results}
    if verdicts and verdicts == {Verdict.INCONCLUSIVE}:
        return 2
    return 0


def _emit_json_error(message: str) -> None:
    """Print a JSON-formatted error to stderr and exit with code 1."""
    click.echo(json.dumps({"error": message}), err=True)
    sys.exit(1)


@click.command()
@click.option(
    "--pdf",
    required=True,
    type=click.Path(exists=False),  # We validate manually for better error messages
    help="Path to the AD PDF file.",
)
@click.option("--type", "aircraft_type", required=True, help="Aircraft type string.")
@click.option(
    "--msn",
    required=True,
    multiple=True,
    type=int,
    help="MSN(s) to check (repeat for multiple).",
)
@click.option(
    "--json",
    "output_json",
    is_flag=True,
    default=False,
    help="Output JSON instead of human-readable text.",
)
@click.option(
    "--verbose",
    is_flag=True,
    default=False,
    help="Enable DEBUG logging.",
)
@click.option(
    "--provider",
    type=click.Choice(["openai", "anthropic"]),
    default=None,
    help="LLM provider to use (default: auto-detected from env).",
)
@click.option(
    "--no-cache",
    "no_cache",
    is_flag=True,
    default=False,
    help="Bypass the analysis cache and always re-run OCR + LLM.",
)
def main(
    pdf: str,
    aircraft_type: str,
    msn: tuple[int, ...],
    output_json: bool,
    verbose: bool,
    provider: str | None,
    no_cache: bool,
) -> None:
    """AD Check by AirNxt — check airworthiness directive applicability."""
    if verbose:
        logging.basicConfig(level=logging.DEBUG)
        logging.debug("Verbose mode enabled.")

    try:
        # 1. Resolve provider (raises ConfigurationError if no key found).
        active_provider = detect_provider(provider)

        if verbose:
            click.echo(f"Using provider: {active_provider}", err=True)

        # 2. OCR + Parse (cached unless --no-cache).
        cache_hit = False
        if no_cache:
            if verbose:
                click.echo(f"Running OCR on: {pdf} (cache bypassed)", err=True)
            text = extract_text_sync(pdf, provider=active_provider)
            if verbose:
                click.echo("Parsing AD data...", err=True)
            ad_data = extract_ad_data_sync(text, provider=active_provider)
        else:
            pdf_bytes = Path(pdf).read_bytes()
            ad_data, cache_hit = get_or_extract_sync(
                pdf_bytes, pdf, active_provider
            )
            if verbose:
                status = "Cache hit — skipping OCR and LLM." if cache_hit else "Cache miss — running full pipeline."
                click.echo(status, err=True)

        # 4. Match — check MSN applicability.
        fleet = FleetInput(aircraft_type=aircraft_type, msns=list(msn))
        msn_results = check_applicability(ad_data, fleet)

        result = ADCheckResult(ad=ad_data, results=msn_results, cache_hit=cache_hit)

        # 5. Output.
        if output_json:
            click.echo(result.model_dump_json(indent=2))
        else:
            _print_human(result)

        sys.exit(_exit_code(result))

    except ConfigurationError as exc:
        msg = (
            f"Configuration error: {exc}\n"
            "Set OPENAI_API_KEY or ANTHROPIC_API_KEY and retry."
        )
        if output_json:
            _emit_json_error(str(exc))
        else:
            click.echo(click.style(msg, fg="red"), err=True)
            sys.exit(1)

    except FileNotFoundError as exc:
        msg = f"PDF not found: {exc}"
        if output_json:
            _emit_json_error(msg)
        else:
            click.echo(click.style(msg, fg="red"), err=True)
            sys.exit(1)

    except Exception as exc:  # noqa: BLE001
        msg = f"Unexpected error: {exc}"
        if output_json:
            _emit_json_error(msg)
        else:
            click.echo(click.style(msg, fg="red"), err=True)
            sys.exit(1)


if __name__ == "__main__":
    main()
