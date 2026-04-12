"""Deterministic MSN applicability matcher — no external API calls."""

from .models import ADExtraction, FleetInput, MSNRange, MSNResult, Verdict


def check_applicability(ad: ADExtraction, fleet: FleetInput) -> list[MSNResult]:
    """Return a :class:`MSNResult` for every unique MSN in *fleet*.

    Logic (in order):
    1. If the aircraft type does not match the AD, verdict = NOT_APPLICABLE.
    2. If the AD has no MSN scoping (no ranges, no explicit list):
       - Has effectivity conditions → INCONCLUSIVE (manual review needed).
       - No conditions → APPLICABLE to all aircraft of the type.
    3. If the MSN falls within any range or explicit list entry:
       - Has effectivity conditions → INCONCLUSIVE.
       - No conditions → APPLICABLE.
    4. MSN outside all ranges/lists → NOT_APPLICABLE.
    """
    results: list[MSNResult] = []
    seen_msns: set[int] = set()

    for msn in fleet.msns:
        if msn in seen_msns:
            continue
        seen_msns.add(msn)

        # Step 1: Aircraft type check.
        if not _check_type_match(fleet.aircraft_type, ad.aircraft_types):
            results.append(
                MSNResult(
                    msn=msn,
                    verdict=Verdict.NOT_APPLICABLE,
                    confidence=0.85,
                    reasoning=(
                        f"Aircraft type '{fleet.aircraft_type}' does not match AD "
                        f"affected types: {ad.aircraft_types}"
                    ),
                )
            )
            continue

        # Step 2: MSN scope check.
        msn_match = _check_msn_match(msn, ad.msn_ranges, ad.msn_list)
        has_conditions = bool(ad.effectivity_conditions)

        if not ad.msn_ranges and not ad.msn_list:
            # AD applies to all aircraft of this type — no MSN scoping.
            if has_conditions:
                results.append(
                    MSNResult(
                        msn=msn,
                        verdict=Verdict.INCONCLUSIVE,
                        confidence=0.60,
                        reasoning=(
                            f"AD applies to all {fleet.aircraft_type} but has "
                            f"additional conditions: "
                            f"{'; '.join(ad.effectivity_conditions)}"
                        ),
                    )
                )
            else:
                results.append(
                    MSNResult(
                        msn=msn,
                        verdict=Verdict.APPLICABLE,
                        confidence=0.95,
                        reasoning=(
                            f"AD applies to all {fleet.aircraft_type} aircraft "
                            "(no MSN restriction)"
                        ),
                    )
                )
        elif msn_match:
            if has_conditions:
                results.append(
                    MSNResult(
                        msn=msn,
                        verdict=Verdict.INCONCLUSIVE,
                        confidence=0.60,
                        reasoning=(
                            f"MSN {msn} is within AD scope but applicability depends "
                            f"on: {'; '.join(ad.effectivity_conditions)}"
                        ),
                    )
                )
            else:
                results.append(
                    MSNResult(
                        msn=msn,
                        verdict=Verdict.APPLICABLE,
                        confidence=0.95,
                        reasoning=f"MSN {msn} falls within the AD's affected range/list",
                    )
                )
        else:
            results.append(
                MSNResult(
                    msn=msn,
                    verdict=Verdict.NOT_APPLICABLE,
                    confidence=0.95,
                    reasoning=f"MSN {msn} is outside the AD's affected MSN range/list",
                )
            )

    return results


def _check_type_match(user_type: str, ad_types: list[str]) -> bool:
    """Return True when *user_type* matches any entry in *ad_types*.

    Matching is case-insensitive and handles partial / family matches:
    - "A320-214" matches "A320" or "A320 family"
    - "A320" matches "all airbus a320 family" (substring)
    """
    if not ad_types:
        # No type restriction recorded — treat as universal applicability.
        return True

    user_lower = user_type.lower().strip()

    for ad_type in ad_types:
        ad_lower = ad_type.lower().strip()

        # Exact match.
        if user_lower == ad_lower:
            return True

        # Strip common family suffixes for prefix matching.
        ad_base = ad_lower.replace(" family", "").replace("-family", "").strip()

        # user_type is a variant of the AD type ("A320-214" starts with "A320").
        if user_lower.startswith(ad_base):
            return True

        # AD type is a variant of the user type ("A320-214" starts with "A320").
        if ad_lower.startswith(user_lower):
            return True

        # Substring containment ("all airbus a320" contains "a320").
        if user_lower in ad_lower or ad_lower in user_lower:
            return True

    return False


def _check_msn_match(msn: int, ranges: list[MSNRange], msn_list: list[int]) -> bool:
    """Return True when *msn* is covered by any range or is in *msn_list*."""
    for r in ranges:
        if r.min <= msn <= r.max:
            return True
    return msn in msn_list
