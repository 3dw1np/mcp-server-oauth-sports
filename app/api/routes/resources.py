from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.db import get_db
from app.models.user import User

router = APIRouter()


@router.get("/me")
async def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    return {"email": current_user.email}
