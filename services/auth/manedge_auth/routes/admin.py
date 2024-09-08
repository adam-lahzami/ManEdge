from beanie import PydanticObjectId
from fastapi import Depends, HTTPException, APIRouter
from fastapi.security import HTTPBearer
from pydantic import EmailStr
from starlette import status

from manedge_auth.models import User, UserAccountStatus
from manedge_auth.schemas import UserResponse
from manedge_auth.utils.auth import hash_password
from manedge_auth.utils.confirmation_code import assign_confirmation_code, send_confirmation_code_email
from manedge_auth.utils.dependencies import get_current_admin
from manedge_auth.utils.passwords import generate_secure_password
from manedge_auth.utils.registration_email import send_password_reset_email

router = APIRouter(prefix="/admin", tags=["Registration"])

security = HTTPBearer(auto_error=False)

@router.post("/reset/password", tags=["Admin"], description="Allows an admin to force reset a user's password")
async def request_password_reset(email: EmailStr, current_admin: UserResponse = Depends(get_current_admin)):
    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return await _password_reset(user)


async def _password_reset(user):
    temp_password = generate_secure_password()
    hashed = hash_password(temp_password)
    user.hashed_password = hashed
    await user.save()
    await send_password_reset_email(user, temp_password)
    return {"message": "Password reset, email sent"}


@router.post("/reset/email", tags=["Admin"], description="Allows an admin to force reset a user's email")
async def request_email_reset(email: EmailStr, new_email: EmailStr, current_admin: UserResponse = Depends(get_current_admin)):
    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.email = new_email
    await user.save()
    await _password_reset(user)

    return {"message": "Email changed"}

@router.post("/reset/phone", tags=["Admin"], description="Allows an admin to force reset a user's email")
async def request_phone_reset(phone: EmailStr, new_phone: EmailStr, current_admin: UserResponse = Depends(get_current_admin)):
    user = await User.find_one(User.phone_number == phone)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED)

@router.post("/block/user", tags=["Admin"], description="Allows an admin to block or allow a user")
async def user_status(user_id: PydanticObjectId, block: bool, current_admin: UserResponse = Depends(get_current_admin)):
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.account_state = UserAccountStatus.blocked if block else UserAccountStatus.active
    await user.save()
