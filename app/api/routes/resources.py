from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.user import User

router = APIRouter()


@router.get("/me")
async def me(db: Session = Depends(get_db)) -> dict:
    user = db.query(User).order_by(User.id.asc()).first()
    if not user:
        return {"user": None}
    return {
        "id": user.id,
        "email": user.email,
        "provider": user.provider,
        "expires_at": user.expires_at,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }
