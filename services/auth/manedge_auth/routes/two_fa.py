from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.security import HTTPBearer
from pydantic import EmailStr
from starlette import status

from manedge_auth.config import settings
from manedge_auth.models import User, TwoFaMethod
from manedge_auth.schemas import TokenResponse
from manedge_auth.utils.jwt_utils import create_tokens

router = APIRouter(prefix="/two_fa", tags=["Two factor authentication"])

security = HTTPBearer(auto_error=False)

@router.put("/enable",
            status_code=status.HTTP_204_NO_CONTENT)
async def update_2fa(email: EmailStr, twot_fa: Optional[TwoFaMethod]):
    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid user")

    # Clear 2FA fields
    user.two_fa_method = twot_fa
    await user.save()
