"""Tests for rate limiting logic."""

from __future__ import annotations

from uuid import UUID

import pytest

from api.routers.register import _DAILY_CHECK_LIMIT


class TestRateLimitConstants:
    """Verify rate limit configuration."""

    def test_daily_check_limit_is_10(self):
        assert _DAILY_CHECK_LIMIT == 10

    def test_ip_registration_limit_is_3(self):
        from api.routers.register import _IP_REGISTRATION_LIMIT

        assert _IP_REGISTRATION_LIMIT == 3
