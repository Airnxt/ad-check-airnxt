"""Streamlit UI for AD Check by AirNxt."""

from __future__ import annotations

import tempfile
import os
from pathlib import Path

import streamlit as st

from ad_check.cache import get_or_extract_sync
from ad_check.models import ADExtraction, FleetInput, MSNResult, Verdict
from ad_check.provider import ConfigurationError, detect_provider
from ad_check.matcher import check_applicability

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="AD Check by AirNxt",
    page_icon="✈️",
    layout="centered",
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_PROVIDER_MAP: dict[str, str | None] = {
    "Auto-detect": None,
    "OpenAI": "openai",
    "Anthropic": "anthropic",
}

_VERDICT_STYLE: dict[Verdict, tuple[str, str]] = {
    Verdict.APPLICABLE: ("#d4edda", "#155724"),        # green bg, dark green text
    Verdict.NOT_APPLICABLE: ("#f8d7da", "#721c24"),    # red bg, dark red text
    Verdict.INCONCLUSIVE: ("#fff3cd", "#856404"),       # amber bg, dark amber text
}


def _parse_msns(raw: str) -> list[int] | None:
    """Parse a comma-separated MSN string into a list of ints.

    Returns None when any token is not a valid integer.
    """
    tokens = [t.strip() for t in raw.split(",") if t.strip()]
    if not tokens:
        return None
    try:
        return [int(t) for t in tokens]
    except ValueError:
        return None


def _verdict_badge(verdict: Verdict) -> str:
    """Return an HTML badge span for *verdict*."""
    bg, fg = _VERDICT_STYLE[verdict]
    label = verdict.value.replace("_", " ")
    return (
        f'<span style="background-color:{bg};color:{fg};'
        f'padding:3px 10px;border-radius:12px;font-weight:600;'
        f'font-size:0.85rem;">{label}</span>'
    )


def _render_results_table(results: list[MSNResult]) -> None:
    """Render per-MSN results as an HTML table with coloured verdict badges."""
    rows_html = ""
    for r in results:
        bg, _ = _VERDICT_STYLE[r.verdict]
        badge = _verdict_badge(r.verdict)
        confidence_pct = f"{r.confidence * 100:.0f}%"
        rows_html += (
            f"<tr style='background-color:{bg}11'>"
            f"<td style='padding:8px 12px;font-weight:600'>{r.msn}</td>"
            f"<td style='padding:8px 12px'>{badge}</td>"
            f"<td style='padding:8px 12px;text-align:center'>{confidence_pct}</td>"
            f"<td style='padding:8px 12px;font-size:0.9rem'>{r.reasoning}</td>"
            f"</tr>"
        )

    table_html = f"""
    <table style='width:100%;border-collapse:collapse;border:1px solid #dee2e6;border-radius:6px;overflow:hidden'>
      <thead>
        <tr style='background-color:#f8f9fa'>
          <th style='padding:10px 12px;text-align:left;border-bottom:2px solid #dee2e6'>MSN</th>
          <th style='padding:10px 12px;text-align:left;border-bottom:2px solid #dee2e6'>Verdict</th>
          <th style='padding:10px 12px;text-align:center;border-bottom:2px solid #dee2e6'>Confidence</th>
          <th style='padding:10px 12px;text-align:left;border-bottom:2px solid #dee2e6'>Reasoning</th>
        </tr>
      </thead>
      <tbody>
        {rows_html}
      </tbody>
    </table>
    """
    st.markdown(table_html, unsafe_allow_html=True)


def _render_ad_metadata(ad: ADExtraction) -> None:
    """Render the extracted AD metadata section."""
    st.subheader("AD Metadata")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**AD Number:** {ad.ad_number or '—'}")
        st.markdown(f"**Type Certificate Holder:** {ad.type_certificate_holder or '—'}")
    with col2:
        st.markdown(f"**Title:** {ad.title or '—'}")
        st.markdown(f"**Compliance Deadline:** {ad.compliance_deadline or '—'}")

    if ad.aircraft_types:
        st.markdown(f"**Aircraft Types:** {', '.join(ad.aircraft_types)}")

    if ad.effectivity_conditions:
        st.markdown("**Applicability Summary:**")
        for cond in ad.effectivity_conditions:
            st.markdown(f"- {cond}")

    if ad.required_action:
        with st.expander("Required Action"):
            st.write(ad.required_action)

    if ad.notes:
        with st.expander("Notes"):
            st.write(ad.notes)


def _run_check(
    pdf_bytes: bytes,
    pdf_path: str,
    aircraft_type: str,
    msns: list[int],
    provider_override: str | None,
) -> tuple[ADExtraction, list[MSNResult], bool]:
    """Run OCR, LLM extraction, and applicability matching.

    Uses the file-based cache to skip OCR + LLM when the same PDF has already
    been analysed.  Returns ``(ad, results, cache_hit)``.
    """
    resolved_provider = detect_provider(provider_override)

    with st.spinner(f"Analysing AD with {resolved_provider.capitalize()}…"):
        ad, cache_hit = get_or_extract_sync(
            pdf_bytes, pdf_path, resolved_provider
        )

    fleet = FleetInput(aircraft_type=aircraft_type, msns=msns)
    results = check_applicability(ad, fleet)

    return ad, results, cache_hit


# ---------------------------------------------------------------------------
# Main UI
# ---------------------------------------------------------------------------

def main() -> None:
    # Header
    st.title("AD Check by AirNxt")
    st.markdown(
        "Upload an EASA Airworthiness Directive PDF and check whether it applies "
        "to your fleet of aircraft by MSN."
    )
    st.divider()

    # --- Inputs ---
    uploaded_file = st.file_uploader(
        "Airworthiness Directive (PDF)",
        type=["pdf"],
        help="Upload the EASA AD PDF. Maximum 200 MB.",
    )

    aircraft_type = st.text_input(
        "Aircraft Type",
        placeholder="e.g. A320-214",
        help="The aircraft type designator for the aircraft you want to check.",
    )

    msn_raw = st.text_input(
        "MSNs (comma-separated)",
        placeholder="e.g. 1234, 5678, 9012",
        help="Enter one or more Manufacturer Serial Numbers separated by commas.",
    )

    provider_label = st.selectbox(
        "LLM Provider",
        options=list(_PROVIDER_MAP.keys()),
        index=0,
        help=(
            "Auto-detect checks for OPENAI_API_KEY then ANTHROPIC_API_KEY. "
            "You can override the provider here."
        ),
    )

    # Validate MSN input for inline feedback
    msns: list[int] | None = None
    msn_error: str | None = None
    if msn_raw.strip():
        msns = _parse_msns(msn_raw)
        if msns is None:
            msn_error = "MSNs must be integers separated by commas."
            st.error(msn_error)

    # Button is enabled only when all required inputs are present and valid
    ready = bool(uploaded_file and aircraft_type.strip() and msns)
    check_clicked = st.button(
        "Check Applicability",
        type="primary",
        disabled=not ready,
    )

    st.divider()

    # --- Processing ---
    if check_clicked and ready:
        assert uploaded_file is not None
        assert msns is not None

        provider_override = _PROVIDER_MAP[str(provider_label)]

        # Save the uploaded file to a temporary path that py-zerox can read
        suffix = Path(uploaded_file.name).suffix or ".pdf"
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        try:
            pdf_bytes = uploaded_file.getvalue()
            tmp_file.write(pdf_bytes)
            tmp_file.flush()
            tmp_file.close()

            ad, results, cache_hit = _run_check(
                pdf_bytes=pdf_bytes,
                pdf_path=tmp_file.name,
                aircraft_type=aircraft_type.strip(),
                msns=msns,
                provider_override=provider_override,
            )
        except ConfigurationError as exc:
            st.error(
                f"Configuration error: {exc}\n\n"
                "Please set your API key as an environment variable:\n"
                "- **OpenAI**: `export OPENAI_API_KEY=sk-...`\n"
                "- **Anthropic**: `export ANTHROPIC_API_KEY=sk-ant-...`"
            )
            return
        except Exception as exc:
            st.error(f"An error occurred: {exc}")
            return
        finally:
            try:
                os.unlink(tmp_file.name)
            except OSError:
                pass

        # --- Results ---
        if cache_hit:
            st.success("Analysis complete (cached — OCR and LLM skipped).")
        else:
            st.success("Analysis complete.")

        # Supersession warnings
        if ad.supersedes:
            st.warning(
                "This AD supersedes the following ADs — ensure those are "
                f"no longer being tracked separately: **{', '.join(ad.supersedes)}**"
            )

        _render_ad_metadata(ad)
        st.divider()

        st.subheader("Applicability Results")
        _render_results_table(results)

        # Summary counts
        counts = {v: 0 for v in Verdict}
        for r in results:
            counts[r.verdict] += 1

        st.markdown("")
        c1, c2, c3 = st.columns(3)
        c1.metric("Applicable", counts[Verdict.APPLICABLE])
        c2.metric("Not Applicable", counts[Verdict.NOT_APPLICABLE])
        c3.metric("Inconclusive", counts[Verdict.INCONCLUSIVE])

    # --- Footer ---
    st.divider()
    st.markdown(
        "<p style='text-align:center;color:#6c757d;font-size:0.85rem'>"
        "Powered by AirNxt | <a href='https://airnxt.ai' style='color:#6c757d'>airnxt.ai</a>"
        "</p>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
