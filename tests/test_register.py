"""Tests for the registration endpoint and auth helpers."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from api.main import app


@pytest.fixture
async def mock_db_pool():
    """Mock the database pool for tests that don't need a real DB."""
    with patch("api.db.pool") as mock_pool:
        conn = AsyncMock()
        mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=conn)
        mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
        yield mock_pool, conn


@pytest.fixture
async def client():
    """Create an async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


class TestEmailValidation:
    """Test professional email validation."""

    def test_gmail_rejected(self):
        from api.routers.register import _validate_professional_email
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            _validate_professional_email("test@gmail.com")
        assert exc_info.value.status_code == 422
        assert "professional" in exc_info.value.detail.lower()

    def test_yahoo_rejected(self):
        from api.routers.register import _validate_professional_email
        from fastapi import HTTPException

        with pytest.raises(HTTPException):
            _validate_professional_email("test@yahoo.com")

    def test_hotmail_rejected(self):
        from api.routers.register import _validate_professional_email
        from fastapi import HTTPException

        with pytest.raises(HTTPException):
            _validate_professional_email("test@hotmail.com")

    def test_professional_email_accepted(self):
        from api.routers.register import _validate_professional_email

        # Should not raise
        _validate_professional_email("sarah@acme-aviation.com")

    def test_exact_domain_match_not_substring(self):
        from api.routers.register import _validate_professional_email

        # gmail.com.evil.com should NOT be blocked (different domain)
        _validate_professional_email("test@gmail.com.evil.com")

    def test_case_insensitive(self):
        from api.routers.register import _validate_professional_email
        from fastapi import HTTPException

        with pytest.raises(HTTPException):
            _validate_professional_email("test@Gmail.Com")


class TestPhoneValidation:
    """Test phone number validation."""

    def test_valid_phone_international(self):
        from api.routers.register import _validate_phone

        _validate_phone("+44 20 7946 0958")

    def test_valid_phone_us(self):
        from api.routers.register import _validate_phone

        _validate_phone("(212) 555-0100")

    def test_valid_phone_simple(self):
        from api.routers.register import _validate_phone

        _validate_phone("1234567")

    def test_invalid_phone_too_short(self):
        from api.routers.register import _validate_phone
        from fastapi import HTTPException

        with pytest.raises(HTTPException):
            _validate_phone("123")

    def test_invalid_phone_letters(self):
        from api.routers.register import _validate_phone
        from fastapi import HTTPException

        with pytest.raises(HTTPException):
            _validate_phone("not-a-phone")


class TestIPHashing:
    """Test IP hashing with salt."""

    def test_hash_deterministic(self):
        from api.routers.register import _hash_ip

        h1 = _hash_ip("192.168.1.1")
        h2 = _hash_ip("192.168.1.1")
        assert h1 == h2

    def test_different_ips_different_hashes(self):
        from api.routers.register import _hash_ip

        h1 = _hash_ip("192.168.1.1")
        h2 = _hash_ip("10.0.0.1")
        assert h1 != h2

    def test_hash_is_hex_string(self):
        from api.routers.register import _hash_ip

        h = _hash_ip("192.168.1.1")
        assert len(h) == 64  # SHA-256 hex
        int(h, 16)  # Should be valid hex
