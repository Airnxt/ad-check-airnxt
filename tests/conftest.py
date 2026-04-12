"""Shared pytest fixtures for AD Check test suite."""

import pytest

from ad_check.models import ADExtraction, FleetInput, MSNRange


@pytest.fixture
def sample_ad_extraction() -> ADExtraction:
    """Basic AD with MSN range 100-6000, no effectivity conditions."""
    return ADExtraction(
        ad_number="2024-0123",
        title="Wing Spar Inspection",
        aircraft_types=["A320-214"],
        msn_ranges=[MSNRange(min=100, max=6000)],
        effectivity_conditions=[],
    )


@pytest.fixture
def sample_ad_with_conditions() -> ADExtraction:
    """AD with MSN range 100-6000 AND an effectivity condition."""
    return ADExtraction(
        ad_number="2024-0123",
        title="Wing Spar Inspection",
        aircraft_types=["A320-214"],
        msn_ranges=[MSNRange(min=100, max=6000)],
        effectivity_conditions=["mod 12345 not embodied"],
    )


@pytest.fixture
def sample_ad_with_list() -> ADExtraction:
    """AD with explicit MSN list instead of a range."""
    return ADExtraction(
        ad_number="2024-0123",
        title="Wing Spar Inspection",
        aircraft_types=["A320-214"],
        msn_list=[1000, 2000, 3000, 4000],
        effectivity_conditions=[],
    )


@pytest.fixture
def sample_ad_all_type() -> ADExtraction:
    """AD that applies to all A320-214 aircraft — no MSN scoping."""
    return ADExtraction(
        ad_number="2024-0123",
        title="Wing Spar Inspection",
        aircraft_types=["A320-214"],
        msn_ranges=[],
        msn_list=[],
        effectivity_conditions=[],
    )


@pytest.fixture
def sample_fleet() -> FleetInput:
    """Fleet with three MSNs to check against an A320-214 AD."""
    return FleetInput(
        aircraft_type="A320-214",
        msns=[1234, 5678, 9012],
    )
