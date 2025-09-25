from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
import httpx

from app.core.db import get_db
from app.models.user import User
from app.schemas.strava import StravaActivity, StravaAthlete
from app.services.strava_client import get_recent_activities as svc_get_recent_activities, get_activity as svc_get_activity

router = APIRouter()


def _get_active_strava_user(db: Session) -> User:
    user = (
        db.query(User)
        .filter(User.provider == "strava")
        .order_by(User.id.asc())
        .first()
    )
    if not user or not user.access_token:
        raise HTTPException(status_code=404, detail={
            "message": "No Strava user found. Authorize via /oauth/authorize first.",
        })
    return user


@router.get("/activities")
async def list_activities(
    limit: int = Query(10, ge=1, le=200),
    db: Session = Depends(get_db),
) -> List[StravaActivity]:
    user = _get_active_strava_user(db)
    try:
        return await svc_get_recent_activities(db, user, limit=limit)
    except httpx.HTTPStatusError as e:
        res = e.response
        detail: dict[str, Any]
        if res is not None:
            try:
                detail = {"status": res.status_code, "body": res.json()}
            except Exception:
                detail = {"status": res.status_code, "body": res.text}
        else:
            detail = {"message": str(e)}
        raise HTTPException(status_code=(res.status_code if res is not None else 502), detail=detail)


@router.get("/activities/{activity_id}")
async def get_activity(
    activity_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
) -> StravaActivity:
    user = _get_active_strava_user(db)
    try:
        return await svc_get_activity(db, user, activity_id=activity_id)
    except httpx.HTTPStatusError as e:
        res = e.response
        detail: dict[str, Any]
        if res is not None:
            try:
                detail = {"status": res.status_code, "body": res.json()}
            except Exception:
                detail = {"status": res.status_code, "body": res.text}
        else:
            detail = {"message": str(e)}
        raise HTTPException(status_code=(res.status_code if res is not None else 502), detail=detail)
