from typing import Any
from urllib.parse import urlencode
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
import httpx

from app.core import config
from app.core.db import get_db
from app.services.oauth_service import exchange_code_for_token
from app.services.user_service import get_or_create_user_by_email

router = APIRouter()


@router.get("/authorize")
async def authorize(scope: str = Query("read")) -> dict[str, Any]:
    if not (config.STRAVA_CLIENT_ID and config.STRAVA_REDIRECT_URI):
        raise HTTPException(status_code=500, detail="OAuth environment not configured")

    params = {
        "client_id": config.STRAVA_CLIENT_ID,
        "redirect_uri": config.STRAVA_REDIRECT_URI,
        "response_type": "code",
        "scope": scope,
    }
    # Strava authorize URL documented by Strava, placeholder here
    authorize_url = f"https://www.strava.com/oauth/authorize?{urlencode(params)}"
    return {"authorize_url": authorize_url}


@router.get("/callback")
async def callback(code: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not (config.STRAVA_CLIENT_ID and config.STRAVA_CLIENT_SECRET and config.STRAVA_REDIRECT_URI):
        raise HTTPException(status_code=500, detail="OAuth environment not configured")
    try:
        token_data = await exchange_code_for_token(
            code=code,
            client_id=config.STRAVA_CLIENT_ID,
            client_secret=config.STRAVA_CLIENT_SECRET,
            redirect_uri=config.STRAVA_REDIRECT_URI,
        )
        # Persist token_data to DB
        athlete = token_data.get("athlete") or {}
        athlete_id = athlete.get("id") or "unknown"
        # Build a stable local identifier for the user; email field is required in our model
        pseudo_email = f"strava_{athlete_id}@local"
        user = get_or_create_user_by_email(db, pseudo_email)
        user.provider = "strava"
        user.access_token = token_data.get("access_token")
        user.refresh_token = token_data.get("refresh_token")
        # Compute access token expiry
        expires_at_ts = token_data.get("expires_at")  # epoch seconds (UTC) if provided by Strava
        expires_in = token_data.get("expires_in")
        if isinstance(expires_at_ts, (int, float)):
            user.expires_at = datetime.fromtimestamp(int(expires_at_ts), tz=timezone.utc)
        elif isinstance(expires_in, (int, float)):
            user.expires_at = datetime.now(tz=timezone.utc) + timedelta(seconds=int(expires_in))
        user.updated_at = datetime.now(tz=timezone.utc)
        db.add(user)
        db.commit()
        
        return {"strava_auth": token_data}
    except httpx.HTTPStatusError as e:
        res = e.response
        # Try to parse provider error body
        err_payload: dict[str, Any]
        if res is not None:
            try:
                err_payload = res.json()
            except Exception:
                err_payload = {"message": res.text}
        else:
            err_payload = {"message": str(e)}
        raise HTTPException(
            status_code=(res.status_code if res is not None else 502),
            detail={
                "provider": "strava",
                "status": (res.status_code if res is not None else None),
                "error": err_payload,
            },
        )
    except httpx.RequestError as e:
        # Network/transport-level issue
        raise HTTPException(
            status_code=502,
            detail={
                "provider": "strava",
                "error": "network_error",
                "message": str(e),
            },
        )
