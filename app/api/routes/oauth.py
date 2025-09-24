from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
import httpx

from app.core import config
from app.core.db import get_db
from app.services.oauth_service import exchange_code_for_token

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
        # Persist token_data to DB as needed
        return {"token": token_data}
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
