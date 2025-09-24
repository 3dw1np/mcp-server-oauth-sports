from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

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

    token_data = await exchange_code_for_token(
        code=code,
        client_id=config.STRAVA_CLIENT_ID,
        client_secret=config.STRAVA_CLIENT_SECRET,
        redirect_uri=config.STRAVA_REDIRECT_URI,
    )
    # Persist token_data to DB as needed
    return {"token": token_data}
