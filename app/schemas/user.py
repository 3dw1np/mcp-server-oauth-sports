from pydantic import BaseModel, EmailStr
from datetime import datetime


class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    # No password field since the User model does not store hashed_password anymore
    pass


class UserRead(UserBase):
    id: int
    provider: str | None = None
    expires_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
