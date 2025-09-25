from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from authlib.integrations.httpx_client import AsyncOAuth2Client
from sqlalchemy.orm import Session

from app.core import app_config
from app.models.user import User

AUTH_URL = "https://www.strava.com/oauth/authorize"
TOKEN_URL = "https://www.strava.com/oauth/token"


def make_async_client(token: Optional[dict] = None) -> AsyncOAuth2Client:
    return AsyncOAuth2Client(
        client_id=app_config.STRAVA_CLIENT_ID,
        client_secret=app_config.STRAVA_CLIENT_SECRET,
        token=token,
        timeout=20,
    )


def to_token_dict(user: Optional[User]) -> Optional[dict[str, Any]]:
    if not user or not user.access_token:
        return None
    exp = int(user.expires_at.timestamp()) if user.expires_at else None
    return {
        "access_token": user.access_token,
        "refresh_token": user.refresh_token,
        "token_type": "Bearer",
        "expires_at": exp,
    }


def apply_token_to_user(user: User, token: dict[str, Any]) -> None:
    user.access_token = token.get("access_token", user.access_token)
    if token.get("refresh_token"):
        user.refresh_token = token["refresh_token"]
    if token.get("expires_at"):
        user.expires_at = datetime.fromtimestamp(int(token["expires_at"]), tz=timezone.utc)
    elif token.get("expires_in"):
        user.expires_at = datetime.now(tz=timezone.utc) + timedelta(seconds=int(token["expires_in"]))
    
    user.updated_at = datetime.now(tz=timezone.utc)


async def refresh_user_token_async(db: Session, user: User) -> Optional[dict[str, Any]]:
    """Refresh a user's token asynchronously using AsyncOAuth2Client.
    Returns the new token dict if refreshed, otherwise None.
    """
    if not user.refresh_token:
        return None
    client = make_async_client(to_token_dict(user))
    new_token = await client.refresh_token(
        TOKEN_URL,
        refresh_token=user.refresh_token,
        client_id=app_config.STRAVA_CLIENT_ID,
        client_secret=app_config.STRAVA_CLIENT_SECRET,
    )
    if new_token:
        apply_token_to_user(user, new_token)
        db.add(user)
        db.commit()
        return new_token
    return None
