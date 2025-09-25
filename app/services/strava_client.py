from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import Any, Optional

from sqlalchemy.orm import Session
from authlib.integrations.httpx_client import AsyncOAuth2Client
import httpx

from app.core import app_config
from app.models.user import User
from app.services.authlib_client import (
    make_async_client as _make_async_client,
    to_token_dict,
    refresh_user_token_async,
)

BASE_API = "https://www.strava.com/api/v3"
TOKEN_GRACE_SECONDS = 30


def _is_token_expired(user: Optional[User]) -> bool:
    if not user or not user.expires_at:
        return False
    now = datetime.now(tz=timezone.utc)
    expires_at = user.expires_at
    # Ensure both datetimes are timezone-aware before comparing
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at <= now + timedelta(seconds=TOKEN_GRACE_SECONDS)


async def _ensure_fresh_token(db: Session, user: User) -> None:
    if _is_token_expired(user):
        await refresh_user_token_async(db, user)


def make_client(user: Optional[User] = None) -> AsyncOAuth2Client:
    """
    Create an AsyncOAuth2Client preconfigured for Strava with the given user's token if provided.
    """
    token = to_token_dict(user) if user else None
    return _make_async_client(token=token)


def _auth_headers(user: User) -> dict[str, str]:
    headers: dict[str, str] = {"Accept": "application/json"}
    if user.access_token:
        headers["Authorization"] = f"Bearer {user.access_token}"
    return headers


async def get_athlete(db: Session, user: User) -> dict[str, Any]:
    """
    Fetch the authenticated athlete profile.
    Docs: GET /athlete
    """
    await _ensure_fresh_token(db, user)
    client = make_client(user)
    try:
        resp = await client.get(
            f"{BASE_API}/athlete",
            headers=_auth_headers(user),
        )
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            raise ValueError("Unexpected response format from Strava: expected an object")
        return data  # type: ignore[return-value]
    except httpx.HTTPStatusError:
        raise


async def get_recent_activities(db: Session, user: User, limit: int = 10) -> list[dict[str, Any]]:
    """
    Fetch the authenticated athlete's recent activities from Strava.
    Requires the user to have a valid access token. Will auto-refresh if near expiry.
    """
    await _ensure_fresh_token(db, user)
    client = make_client(user)
    try:
        resp = await client.get(
            f"{BASE_API}/athlete/activities",
            params={"per_page": limit},
            headers=_auth_headers(user),
        )
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list):
            raise ValueError("Unexpected response format from Strava: expected a list")
        return data  # type: ignore[return-value]
    except httpx.HTTPStatusError:
        # Re-raise to let API layer format a proper HTTPException
        raise


async def get_activity(db: Session, user: User, activity_id: int) -> dict[str, Any]:
    """
    Fetch a single activity by ID for the authenticated user.
    """
    await _ensure_fresh_token(db, user)
    client = make_client(user)
    try:
        resp = await client.get(
            f"{BASE_API}/activities/{activity_id}",
            headers=_auth_headers(user),
        )
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            raise ValueError("Unexpected response format from Strava: expected an object")
        return data  # type: ignore[return-value]
    except httpx.HTTPStatusError:
        raise
