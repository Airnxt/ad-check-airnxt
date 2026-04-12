"""Tests for deterministic MSN applicability matching logic."""

import pytest

from ad_check.matcher import check_applicability
from ad_check.models import ADExtraction, FleetInput, MSNRange, Verdict


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _single(ad: ADExtraction, aircraft_type: str, msn: int):
    """Run check_applicability for a single MSN and return the MSNResult."""
    fleet = FleetInput(aircraft_type=aircraft_type, msns=[msn])
    results = check_applicability(ad, fleet)
    assert len(results) == 1
    return results[0]


# ---------------------------------------------------------------------------
# Range-based applicability
# ---------------------------------------------------------------------------


class TestRangeApplicability:
    def test_msn_in_range_is_applicable(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "A320-214", 1234)
        assert result.verdict == Verdict.APPLICABLE
        assert result.confidence == pytest.approx(0.95)

    def test_msn_out_of_range_is_not_applicable(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "A320-214", 9012)
        assert result.verdict == Verdict.NOT_APPLICABLE
        assert result.confidence == pytest.approx(0.95)

    def test_boundary_at_range_min_is_applicable(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "A320-214", 100)
        assert result.verdict == Verdict.APPLICABLE

    def test_boundary_at_range_max_is_applicable(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "A320-214", 6000)
        assert result.verdict == Verdict.APPLICABLE

    def test_boundary_one_below_range_min_is_not_applicable(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "A320-214", 99)
        assert result.verdict == Verdict.NOT_APPLICABLE

    def test_boundary_one_above_range_max_is_not_applicable(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "A320-214", 6001)
        assert result.verdict == Verdict.NOT_APPLICABLE


# ---------------------------------------------------------------------------
# Explicit MSN list applicability
# ---------------------------------------------------------------------------


class TestListApplicability:
    def test_msn_in_explicit_list_is_applicable(self, sample_ad_with_list):
        result = _single(sample_ad_with_list, "A320-214", 1000)
        assert result.verdict == Verdict.APPLICABLE

    def test_msn_not_in_explicit_list_is_not_applicable(self, sample_ad_with_list):
        result = _single(sample_ad_with_list, "A320-214", 9999)
        assert result.verdict == Verdict.NOT_APPLICABLE


# ---------------------------------------------------------------------------
# Aircraft type mismatch
# ---------------------------------------------------------------------------


class TestTypeMismatch:
    def test_type_mismatch_is_not_applicable(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "B737-800", 1234)
        assert result.verdict == Verdict.NOT_APPLICABLE
        assert result.confidence == pytest.approx(0.85)

    def test_type_mismatch_confidence_is_0_85(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "B737-800", 5000)
        assert result.confidence == pytest.approx(0.85)


# ---------------------------------------------------------------------------
# Effectivity conditions → INCONCLUSIVE
# ---------------------------------------------------------------------------


class TestEffectivityConditions:
    def test_conditions_present_yields_inconclusive(self, sample_ad_with_conditions):
        result = _single(sample_ad_with_conditions, "A320-214", 1234)
        assert result.verdict == Verdict.INCONCLUSIVE
        assert result.confidence == pytest.approx(0.60)

    def test_msn_in_range_with_conditions_is_inconclusive(self, sample_ad_with_conditions):
        """Even when the MSN is in range, conditions force INCONCLUSIVE."""
        result = _single(sample_ad_with_conditions, "A320-214", 500)
        assert result.verdict == Verdict.INCONCLUSIVE


# ---------------------------------------------------------------------------
# Confidence values
# ---------------------------------------------------------------------------


class TestConfidenceValues:
    def test_applicable_no_conditions_confidence_is_0_95(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "A320-214", 1234)
        assert result.confidence == pytest.approx(0.95)

    def test_not_applicable_range_exclusion_confidence_is_0_95(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "A320-214", 9012)
        assert result.confidence == pytest.approx(0.95)

    def test_not_applicable_type_mismatch_confidence_is_0_85(self, sample_ad_extraction):
        result = _single(sample_ad_extraction, "B737-800", 1234)
        assert result.confidence == pytest.approx(0.85)

    def test_inconclusive_confidence_is_0_60(self, sample_ad_with_conditions):
        result = _single(sample_ad_with_conditions, "A320-214", 1234)
        assert result.confidence == pytest.approx(0.60)


# ---------------------------------------------------------------------------
# All-type AD (no MSN scoping)
# ---------------------------------------------------------------------------


class TestAllTypeAD:
    def test_all_type_ad_type_match_is_applicable(self, sample_ad_all_type):
        result = _single(sample_ad_all_type, "A320-214", 9999)
        assert result.verdict == Verdict.APPLICABLE

    def test_all_type_ad_with_conditions_is_inconclusive(self):
        ad = ADExtraction(
            ad_number="2024-0123",
            aircraft_types=["A320-214"],
            msn_ranges=[],
            msn_list=[],
            effectivity_conditions=["mod 12345 not embodied"],
        )
        result = _single(ad, "A320-214", 9999)
        assert result.verdict == Verdict.INCONCLUSIVE
        assert result.confidence == pytest.approx(0.60)


# ---------------------------------------------------------------------------
# Multiple overlapping ranges
# ---------------------------------------------------------------------------


class TestOverlappingRanges:
    def test_msn_in_overlapping_ranges_is_applicable(self):
        ad = ADExtraction(
            ad_number="2024-0123",
            aircraft_types=["A320-214"],
            msn_ranges=[MSNRange(min=100, max=500), MSNRange(min=400, max=1000)],
            effectivity_conditions=[],
        )
        result = _single(ad, "A320-214", 450)
        assert result.verdict == Verdict.APPLICABLE


# ---------------------------------------------------------------------------
# Case-insensitive and partial type matching
# ---------------------------------------------------------------------------


class TestTypeCaseSensitivity:
    def test_lowercase_fleet_type_matches_ad_type(self, sample_ad_extraction):
        """Fleet 'a320-214' should match AD type 'A320-214'."""
        result = _single(sample_ad_extraction, "a320-214", 1234)
        assert result.verdict == Verdict.APPLICABLE

    def test_partial_type_match(self, sample_ad_extraction):
        """Fleet 'A320-214' should match AD type 'A320' (family match)."""
        ad = ADExtraction(
            ad_number="2024-0123",
            aircraft_types=["A320"],
            msn_ranges=[MSNRange(min=100, max=6000)],
            effectivity_conditions=[],
        )
        result = _single(ad, "A320-214", 1234)
        assert result.verdict == Verdict.APPLICABLE


# ---------------------------------------------------------------------------
# Duplicate MSN deduplication
# ---------------------------------------------------------------------------


class TestDuplicateMSNs:
    def test_duplicate_msns_produce_single_result_each(self):
        ad = ADExtraction(
            ad_number="2024-0123",
            aircraft_types=["A320-214"],
            msn_ranges=[MSNRange(min=100, max=6000)],
            effectivity_conditions=[],
        )
        fleet = FleetInput(aircraft_type="A320-214", msns=[1234, 1234, 5678])
        results = check_applicability(ad, fleet)
        assert len(results) == 2
        msns_returned = [r.msn for r in results]
        assert msns_returned.count(1234) == 1
        assert msns_returned.count(5678) == 1
