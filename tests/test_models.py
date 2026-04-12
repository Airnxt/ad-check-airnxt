"""Tests for Pydantic v2 data models in ad_check.models."""

import pytest
from pydantic import ValidationError

from ad_check.models import ADExtraction, FleetInput, MSNRange, Verdict


class TestMSNRange:
    def test_valid_range(self):
        r = MSNRange(min=1, max=100)
        assert r.min == 1
        assert r.max == 100

    def test_inverted_range_raises(self):
        with pytest.raises(ValidationError):
            MSNRange(min=100, max=1)

    def test_zero_width_range_is_valid(self):
        r = MSNRange(min=50, max=50)
        assert r.min == r.max == 50


class TestADExtraction:
    def test_all_fields_populated(self):
        ad = ADExtraction(
            ad_number="2024-0001",
            title="Fuel Tank Inspection",
            type_certificate_holder="Airbus",
            aircraft_types=["A320-214", "A321-231"],
            type_designations=["A320"],
            msn_ranges=[MSNRange(min=100, max=5000)],
            msn_list=[9999],
            effectivity_conditions=["mod 12345 not embodied"],
            required_action="Inspect fuel tank every 500 FH",
            compliance_deadline="Within 90 days",
            supersedes=["AD 2023-0999"],
            notes="See AMM chapter 28",
        )
        assert ad.ad_number == "2024-0001"
        assert ad.title == "Fuel Tank Inspection"
        assert ad.type_certificate_holder == "Airbus"
        assert len(ad.aircraft_types) == 2
        assert len(ad.msn_ranges) == 1
        assert ad.msn_list == [9999]
        assert len(ad.effectivity_conditions) == 1
        assert ad.supersedes == ["AD 2023-0999"]

    def test_optional_fields_default_to_none(self):
        ad = ADExtraction()
        assert ad.ad_number is None
        assert ad.title is None
        assert ad.type_certificate_holder is None
        assert ad.required_action is None
        assert ad.compliance_deadline is None
        assert ad.notes is None

    def test_list_fields_default_to_empty(self):
        ad = ADExtraction()
        assert ad.aircraft_types == []
        assert ad.type_designations == []
        assert ad.msn_ranges == []
        assert ad.msn_list == []
        assert ad.effectivity_conditions == []
        assert ad.supersedes == []

    def test_empty_lists_accepted(self):
        ad = ADExtraction(
            aircraft_types=[],
            msn_ranges=[],
            msn_list=[],
            effectivity_conditions=[],
        )
        assert ad.aircraft_types == []
        assert ad.msn_ranges == []


class TestFleetInput:
    def test_valid_fleet(self):
        fleet = FleetInput(aircraft_type="A320-214", msns=[1234, 5678])
        assert fleet.aircraft_type == "A320-214"
        assert fleet.msns == [1234, 5678]

    def test_empty_msn_list_raises(self):
        with pytest.raises(ValidationError):
            FleetInput(aircraft_type="A320-214", msns=[])


class TestVerdict:
    def test_all_three_values_exist(self):
        assert Verdict.APPLICABLE
        assert Verdict.NOT_APPLICABLE
        assert Verdict.INCONCLUSIVE

    def test_applicable_string_value(self):
        assert Verdict.APPLICABLE.value == "APPLICABLE"

    def test_not_applicable_string_value(self):
        assert Verdict.NOT_APPLICABLE.value == "NOT_APPLICABLE"

    def test_inconclusive_string_value(self):
        assert Verdict.INCONCLUSIVE.value == "INCONCLUSIVE"
