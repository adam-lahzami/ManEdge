from pydantic import BaseModel, EmailStr
from typing import Optional

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: int
    refresh_expires_in: Optional[int] = None

class UserResponse(BaseModel):
    id: str
    email: EmailStr
    name: Optional[str]
    provider: str
