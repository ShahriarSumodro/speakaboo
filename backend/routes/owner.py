"""
Owner sign-in (/api/studio/login) and the `require_studio_owner` guard used by the owner-only
payment review and metrics routes. Course content is JSON in `backend/content/courses/`, not edited here.
"""

import hmac
import hashlib
import os
import time
from typing import Optional
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from backend.config import load_settings
from backend.engine.account.auth_token import get_auth_secret

router = APIRouter(tags=["owner"])


def _create_studio_token() -> str:
    exp = int(time.time()) + 86400
    payload = f"studio_owner:{exp}"
    sig = hmac.new(get_auth_secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def _verify_studio_token(token: str) -> bool:
    parts = token.split(":")
    if len(parts) != 3 or parts[0] != "studio_owner":
        return False
    try:
        exp = int(parts[1])
    except ValueError:
        return False
    if exp < time.time():
        return False
    payload = f"{parts[0]}:{parts[1]}"
    expected = hmac.new(get_auth_secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(parts[2], expected)


def require_studio_owner(authorization: Optional[str] = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Studio owner authentication required")
    token = authorization[7:].strip()
    if not _verify_studio_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired studio session")
    return "studio_owner"


class StudioLoginRequest(BaseModel):
    password: str


@router.post("/api/studio/login")
async def studio_login(req: StudioLoginRequest):
    """Sign the owner in for payment review and metrics."""
    settings = load_settings()
    expected = settings.studio.owner_password
    if not expected:
        if os.environ.get("TEST_MODE", "").lower() in ("true", "1", "yes"):
            expected = "test-studio-pass"
        else:
            raise HTTPException(
                status_code=503,
                detail="STUDIO_OWNER_PASSWORD is not configured in server .env.",
            )
    if not hmac.compare_digest(req.password, expected):
        raise HTTPException(status_code=403, detail="Invalid studio password")
    return {"token": _create_studio_token(), "role": "owner"}
