"""Registration, user status, and auth helpers for AD Check gate."""

from __future__ import annotations

import hashlib
import logging
import os
import re
from uuid import UUID

import httpx
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request
from pydantic import BaseModel

from ..db import get_pool

logger = logging.getLogger(__name__)

router = APIRouter()

# --- Free email provider blocklist ---

_FREE_EMAIL_DOMAINS: set[str] = {
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
    "protonmail.com", "aol.com", "icloud.com", "mail.com",
    "yandex.com", "zoho.com", "gmx.com", "fastmail.com",
    "tutanota.com", "live.com", "msn.com", "proton.me",
    "yahoo.co.uk", "yahoo.fr", "hotmail.co.uk", "hotmail.fr",
    "googlemail.com", "me.com", "mac.com",
}

_PHONE_PATTERN = re.compile(r"^[\d\s\+\-\(\)]{7,20}$")
_DAILY_CHECK_LIMIT = 10
_IP_REGISTRATION_LIMIT = 3


# --- Request/Response models ---

class RegisterRequest(BaseModel):
    name: str
    email: str
    phone: str
    turnstile_token: str


class RegisterResponse(BaseModel):
    token: str
    name: str
    email: str
    is_new: bool
    checks_remaining: int


class UserStatusResponse(BaseModel):
    name: str
    email: str
    checks_today: int
    checks_remaining: int
    daily_limit: int


# --- Helpers ---

def _hash_ip(ip: str) -> str:
    """SHA-256 hash of IP with salt to prevent rainbow table reversal."""
    salt = os.environ.get("IP_HASH_SALT", "ad-check-default-salt")
    return hashlib.sha256(f"{salt}{ip}".encode()).hexdigest()


def _validate_professional_email(email: str) -> None:
    """Reject free email providers. Uses exact domain match."""
    if "@" not in email or email.count("@") != 1:
        raise HTTPException(status_code=422, detail="Invalid email address.")
    domain = email.split("@")[-1].lower()
    if not domain or "." not in domain:
        raise HTTPException(status_code=422, detail="Invalid email address.")
    if domain in _FREE_EMAIL_DOMAINS:
        raise HTTPException(
            status_code=422,
            detail="Please use your professional work email address.",
        )


def _validate_phone(phone: str) -> None:
    """Basic phone format: 7-20 chars with digits, spaces, +, -, parens."""
    if not _PHONE_PATTERN.match(phone.strip()):
        raise HTTPException(
            status_code=422,
            detail="Invalid phone number format.",
        )


async def _verify_turnstile(token: str, ip: str) -> None:
    """Verify Cloudflare Turnstile token. Skip if secret not configured or token is placeholder."""
    secret = os.environ.get("TURNSTILE_SECRET")
    if not secret:
        logger.warning("TURNSTILE_SECRET not set, skipping verification")
        return
    if token == "not-configured":
        logger.warning("Turnstile token is placeholder, skipping verification")
        return

    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": secret, "response": token, "remoteip": ip},
            )
            result = resp.json()
            if not result.get("success"):
                raise HTTPException(
                    status_code=403,
                    detail="Verification failed. Please refresh and try again.",
                )
        except httpx.HTTPError as exc:
            logger.error("Turnstile verification failed: %s", exc)
            raise HTTPException(
                status_code=503,
                detail="Verification service unavailable. Please try again.",
            ) from exc


async def _check_ip_rate_limit(ip_hash: str) -> None:
    """Reject if this IP has registered >= 3 times in the last 24 hours."""
    pool = get_pool()
    async with pool.acquire() as conn:
        count = await conn.fetchval(
            "SELECT COUNT(*) FROM registrations "
            "WHERE ip_hash = $1 AND created_at >= NOW() - INTERVAL '24 hours'",
            ip_hash,
        )
    if count >= _IP_REGISTRATION_LIMIT:
        raise HTTPException(
            status_code=429,
            detail="Too many registrations from your network. Try again in 24 hours.",
        )


async def _sync_hubspot(name: str, email: str, phone: str) -> None:
    """Fire-and-forget HubSpot contact sync. Logs errors, never raises."""
    api_key = os.environ.get("HUBSPOT_API_KEY")
    if not api_key:
        logger.debug("HUBSPOT_API_KEY not set, skipping sync")
        return

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(
                "https://api.hubapi.com/crm/v3/objects/contacts",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "properties": {
                        "firstname": name.split()[0] if name.strip() else name,
                        "lastname": " ".join(name.split()[1:]) if len(name.split()) > 1 else "",
                        "email": email,
                        "phone": phone,
                        "hs_lead_status": "NEW",
                        "lifecyclestage": "lead",
                        "source": "ad-check-tool",
                    }
                },
            )
            if resp.status_code == 409:
                logger.info("HubSpot contact already exists for %s", email)
            elif resp.is_success:
                logger.info("HubSpot contact created for %s", email)
            else:
                logger.warning("HubSpot sync failed (%d): %s", resp.status_code, resp.text[:200])
    except Exception:
        logger.exception("HubSpot sync error for %s", email)


# --- Auth dependency ---

async def get_current_user(authorization: str = Header(...)) -> dict:
    """Validate Bearer token and return user record."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header.")

    token_str = authorization[7:]
    try:
        token = UUID(token_str)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token format.")

    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, email, token_expires_at FROM users "
            "WHERE token = $1 AND token_expires_at > NOW()",
            token,
        )

    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token.")

    return dict(row)


async def get_checks_remaining(user_id: UUID) -> tuple[int, int]:
    """Return (checks_today, checks_remaining) for a user."""
    pool = get_pool()
    async with pool.acquire() as conn:
        count = await conn.fetchval(
            "SELECT COUNT(*) FROM checks "
            "WHERE user_id = $1 AND created_at >= date_trunc('day', NOW() AT TIME ZONE 'UTC')",
            user_id,
        )
    checks_today = count or 0
    return checks_today, max(0, _DAILY_CHECK_LIMIT - checks_today)


async def record_check(user_id: UUID) -> None:
    """Record a check for rate limiting."""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO checks (user_id) VALUES ($1)",
            user_id,
        )


# --- Endpoints ---

@router.post("/register", response_model=RegisterResponse)
async def register(
    body: RegisterRequest,
    request: Request,
    background_tasks: BackgroundTasks,
) -> RegisterResponse:
    """Register a user (or return existing) to access the AD check tool."""
    # Validate inputs
    name = body.name.strip()
    email = body.email.strip().lower()
    phone = body.phone.strip()

    if not name:
        raise HTTPException(status_code=422, detail="Name is required.")

    _validate_professional_email(email)
    _validate_phone(phone)

    # Turnstile verification
    client_ip = request.client.host if request.client else "unknown"
    await _verify_turnstile(body.turnstile_token, client_ip)

    # IP rate limit
    ip_hash = _hash_ip(client_ip)
    await _check_ip_rate_limit(ip_hash)

    # Atomic upsert: insert or return existing
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO users (name, email, phone)
            VALUES ($1, $2, $3)
            ON CONFLICT (email)
            DO UPDATE SET name = EXCLUDED.name
            RETURNING id, token, name, email, (xmax = 0) AS is_new
            """,
            name, email, phone,
        )

        # Record the registration for IP rate limiting
        await conn.execute(
            "INSERT INTO registrations (ip_hash) VALUES ($1)",
            ip_hash,
        )

    is_new = row["is_new"]
    _, checks_remaining = await get_checks_remaining(row["id"])

    # HubSpot sync (background, non-blocking)
    if is_new:
        background_tasks.add_task(_sync_hubspot, name, email, phone)

    logger.info(
        "User %s: %s (%s)",
        "registered" if is_new else "returned",
        email,
        row["id"],
    )

    return RegisterResponse(
        token=str(row["token"]),
        name=row["name"],
        email=row["email"],
        is_new=is_new,
        checks_remaining=checks_remaining,
    )


@router.get("/user/status", response_model=UserStatusResponse)
async def user_status(
    authorization: str = Header(...),
) -> UserStatusResponse:
    """Get the current user's check usage for today."""
    user = await get_current_user(authorization)
    checks_today, checks_remaining = await get_checks_remaining(user["id"])

    return UserStatusResponse(
        name=user["name"],
        email=user["email"],
        checks_today=checks_today,
        checks_remaining=checks_remaining,
        daily_limit=_DAILY_CHECK_LIMIT,
    )
