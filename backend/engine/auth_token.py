"""
Speakaboo Authentication & Token Security Engine

Issues and verifies signed HMAC-SHA256 bearer tokens for device-based authentication.
Provides PIN hashing for parent dashboard protection and FastAPI auth dependencies.
"""

import os
import time
import json
import hmac
import hashlib
import base64
import logging
from typing import Optional
from fastapi import Header, HTTPException, Depends

logger = logging.getLogger("speakaboo.auth")

_DEV_SECRET = "speakaboo-dev-only-secret-never-use-in-production"


def get_auth_secret() -> str:
    """Signing secret. Read lazily because .env is loaded into os.environ after imports."""
    return os.environ.get("AUTH_SECRET_KEY") or _DEV_SECRET


def assert_secret_configured(dev_mode: bool) -> None:
    """Refuse to start a production server that would sign tokens with the public dev secret."""
    if os.environ.get("AUTH_SECRET_KEY"):
        return
    if dev_mode:
        logger.warning("AUTH_SECRET_KEY is not set: using the DEV secret (allowed only in DEBUG/TEST_MODE).")
        return
    raise RuntimeError(
        "Speakaboo refused to start: AUTH_SECRET_KEY is not set. Anyone could forge login tokens. "
        "Set a long random value in .env (e.g. `python -c \"import secrets; print(secrets.token_urlsafe(48))\"`)."
    )
TOKEN_VALID_SECONDS = 30 * 24 * 3600  # 30 days; the app silently re-authenticates with its device id on 401 and at launch


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    padding = 4 - (len(s) % 4)
    if padding != 4:
        s += "=" * padding
    return base64.urlsafe_b64decode(s.encode("ascii"))


def create_device_token(user_id: str, device_id: str, expires_in: int = TOKEN_VALID_SECONDS) -> str:
    """Create a cryptographically signed device bearer token."""
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    payload = {
        "sub": user_id,
        "device_id": device_id,
        "iat": now,
        "exp": now + expires_in,
    }

    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")

    sig = hmac.new(get_auth_secret().encode("utf-8"), signing_input, hashlib.sha256).digest()
    sig_b64 = _b64url_encode(sig)

    return f"{header_b64}.{payload_b64}.{sig_b64}"


def verify_device_token(token: str) -> dict:
    """Verify signed token signature and expiration.
    
    Returns payload dictionary if valid, raises ValueError otherwise.
    """
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed token format")

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(get_auth_secret().encode("utf-8"), signing_input, hashlib.sha256).digest()

    try:
        actual_sig = _b64url_decode(sig_b64)
    except Exception:
        raise ValueError("Invalid token signature encoding")

    if not hmac.compare_digest(actual_sig, expected_sig):
        raise ValueError("Invalid token signature")

    try:
        payload_bytes = _b64url_decode(payload_b64)
        payload = json.loads(payload_bytes.decode("utf-8"))
    except Exception:
        raise ValueError("Invalid token payload")

    # Check expiration
    exp = payload.get("exp", 0)
    if time.time() > exp:
        raise ValueError("Token has expired")

    return payload


def hash_pin(pin: str) -> str:
    """Hash 4-digit parent PIN using salted SHA-256."""
    salt = get_auth_secret()[:16]
    return hashlib.sha256(f"{salt}:{pin}".encode("utf-8")).hexdigest()


def verify_pin(pin: str, pin_hash: str) -> bool:
    """Constant-time comparison for parent PIN verification."""
    if not pin_hash:
        return False
    calculated = hash_pin(pin)
    return hmac.compare_digest(calculated, pin_hash)


async def get_current_user_id(authorization: Optional[str] = Header(None)) -> str:
    """FastAPI dependency to extract and verify the authenticated user ID."""
    if not authorization:
        # Check if in test mode without token provided
        if os.environ.get("TEST_MODE", "").lower() in ("true", "1", "yes"):
            return "test-user"
        reason = "Authentication token required"
        logger.warning(f"401 Unauthorized: {reason}")
        raise HTTPException(status_code=401, detail=reason)

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        reason = "Invalid Authorization header scheme. Expected Bearer <token>"
        logger.warning(f"401 Unauthorized: {reason}")
        raise HTTPException(status_code=401, detail=reason)

    try:
        payload = verify_device_token(token.strip())
        return payload["sub"]
    except ValueError as e:
        reason = f"Authentication failed: {e}"
        logger.warning(f"401 Unauthorized: {reason}")
        raise HTTPException(status_code=401, detail=reason)


async def get_optional_user_id(authorization: Optional[str] = Header(None)) -> Optional[str]:
    """Extract authenticated user ID if valid Bearer token is present, otherwise None (for try-before-signup)."""
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    try:
        payload = verify_device_token(token.strip())
        return payload.get("sub")
    except ValueError:
        return None


def resolve_target_user(current_user: str, claimed_user: str = "") -> str:
    """The user an action applies to: the signed-in user, never someone else.

    A request may still name a `user_id` (older clients do); it is only honoured when it is
    the signed-in user (or, in TEST_MODE, the shared test user acting for a fixture user).
    """
    if not claimed_user:
        return current_user
    verify_user_access(current_user, claimed_user)
    return claimed_user


def verify_user_access(current_user: str, target_user: str) -> None:
    """Verify that current authenticated user is authorized to access target user's data."""
    # In test mode with test-user, allow access to target
    if current_user == "test-user" and os.environ.get("TEST_MODE", "").lower() in ("true", "1", "yes"):
        return
    if current_user != target_user:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: You cannot access or modify another user's data",
        )
