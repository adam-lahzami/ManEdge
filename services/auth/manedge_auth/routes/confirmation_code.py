from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.security import HTTPBearer
from pydantic import EmailStr

from manedge_auth.models import User, UserConfirmationCode
from manedge_auth.utils.confirmation_code import send_confirmation_code_email, assign_confirmation_code

router = APIRouter(prefix="/confirmation_code", tags=["Confirmation code"])

security = HTTPBearer(auto_error=False)


@router.post("/resend")
async def resend_confirmation_code(email: EmailStr):
    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    code = await assign_confirmation_code(user)
    await send_confirmation_code_email(user, code)
    return {"message": "Confirmation code sent"}

@router.post("/verify")
async def verify_confirmation_code(email: EmailStr, code: str):
    user = await UserConfirmationCode.find_one(User.email == email)
    if not user or user.confirmation_code != code:
        raise HTTPException(status_code=400, detail="Invalid code")

    if datetime.utcnow() > user.confirmation_code_expires_at:
        raise HTTPException(status_code=400, detail="Code expired")

    return {"message": "Code verified successfully"}
