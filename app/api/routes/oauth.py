from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
import httpx

from app.core import app_config
from app.core.db import get_db
from app.services.user_service import get_or_create_user_by_email
from app.services.authlib_client import make_async_client, apply_token_to_user, TOKEN_URL

router = APIRouter()


@router.get("/authorize")
async def authorize(scope: str = Query("read,activity:read")) -> dict[str, Any]:
    if not (app_config.STRAVA_CLIENT_ID and app_config.STRAVA_REDIRECT_URI):
        raise HTTPException(status_code=500, detail="OAuth environment not configured")

    params = {
        "client_id": app_config.STRAVA_CLIENT_ID,
        "redirect_uri": app_config.STRAVA_REDIRECT_URI,
        "response_type": "code",
        "scope": scope,
    }
    # Strava authorize URL documented by Strava, placeholder here
    authorize_url = f"https://www.strava.com/oauth/authorize?{urlencode(params)}"
    return {"authorize_url": authorize_url}


@router.get("/callback")
async def callback(code: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not (app_config.STRAVA_CLIENT_ID and app_config.STRAVA_CLIENT_SECRET and app_config.STRAVA_REDIRECT_URI):
        raise HTTPException(status_code=500, detail="OAuth environment not configured")
    try:
        client = make_async_client()
        token_data = await client.fetch_token(
            TOKEN_URL,
            code=code,
            redirect_uri=app_config.STRAVA_REDIRECT_URI,
            grant_type="authorization_code",
            client_id=app_config.STRAVA_CLIENT_ID,
            client_secret=app_config.STRAVA_CLIENT_SECRET,
            auth=None,  # send client credentials in body (Strava requirement)
        )
        # Persist token_data to DB
        athlete = token_data.get("athlete") or {}
        athlete_id = athlete.get("id") or "unknown"
        # Build a stable local identifier for the user; email field is required in our model
        pseudo_email = f"strava_{athlete_id}@local"
        user = get_or_create_user_by_email(db, pseudo_email)
        user.provider = "strava"
        apply_token_to_user(user, token_data)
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
