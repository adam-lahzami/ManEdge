from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.security import HTTPBearer
from pydantic import EmailStr, BaseModel

from manedge_auth.utils.confirmation_code import assign_confirmation_code, send_confirmation_code_email
from manedge_auth.models import User
from manedge_auth.utils.auth import hash_password

router = APIRouter(prefix="/reset_password", tags=["Registration"])

security = HTTPBearer(auto_error=False)

class PasswordResetRequest(BaseModel):
    email: EmailStr
    new_password: str

@router.post("/request_reset")
async def request_password_reset(email: EmailStr):
    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    code = await assign_confirmation_code(user)
    await send_confirmation_code_email(user, code)

    return {"message": "Password reset code sent"}


@router.post("/reset")
async def reset_password(payload: PasswordResetRequest):
    user = await User.find_one(User.email == payload.email)
    if not user or user.confirmation_code != payload.code:
        raise HTTPException(status_code=400, detail="Invalid confirmation code")

    if datetime.utcnow() > user.confirmation_code_expires_at:
        raise HTTPException(status_code=400, detail="Confirmation code expired")

    # Update password
    user.hashed_password = hash_password(payload.new_password)
    user.confirmation_code = None
    user.confirmation_code_expires_at = None
    await user.save()

    return {"message": "Password reset successful"}
