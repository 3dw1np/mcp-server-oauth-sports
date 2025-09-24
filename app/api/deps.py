from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    # NOTE: For bootstrap purposes we accept a static token. Replace with real token verification.
    if token != "testtoken":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    # Return first user or a dummy in-memory user if none exists yet
    user = db.query(User).first()
    if not user:
        user = User(email="demo@example.com", hashed_password="not-used")
    return user
