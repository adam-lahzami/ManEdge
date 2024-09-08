from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import EmailStr

from manedge_auth.config import settings
from manedge_auth.schemas import UserResponse, TokenResponse
from manedge_auth.utils.dependencies import get_current_user
from manedge_auth.utils.jwt_utils import create_tokens, refresh_access_token
from manedge_auth.models import User, UserLogin, UserAccountStatus
from manedge_auth.utils.auth import verify_password
from manedge_auth.utils.two_fa import generate_2fa_code, send_2fa_sms, send_2fa_email


router = APIRouter(prefix="/login", tags=["Registration"])

security = HTTPBearer(auto_error=False)


@router.post("/", status_code=status.HTTP_200_OK)
async def login(user: UserLogin):
    db_user: User = await User.find_one(User.email == user.email)
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if db_user.account_state == UserAccountStatus.blocked:
        raise HTTPException(status_code=403, detail="Account disabled")

    if db_user.two_fa_method is not None:
        # 🔐 Generate and assign 2FA code
        code = generate_2fa_code()
        db_user.two_fa_code = code
        db_user.two_fa_expires_at = datetime.utcnow() + timedelta(minutes=5)
        await db_user.save()

        # 📤 Send code via preferred method
        if db_user.two_fa_method == "sms" and db_user.phone_number:
            await send_2fa_sms(db_user, code)
        else:
            await send_2fa_email(db_user, code)

        return {
            "message": "2FA required",
            "method": db_user.two_fa_method,
            "expires_in": 300
        }

    #  Issue tokens directly if 2FA not enabled
    tokens = create_tokens(subject=str(db_user.id), data={"email": db_user.email,
                                                          "name": db_user.name,
                                                          "role": db_user.role})
    return TokenResponse(
        access_token=tokens.get("access_token"),
        refresh_token=tokens.get("refresh_token"),
        expires_in=settings.jwt_exp_seconds
    )

@router.post("/verify/mail",
             status_code=status.HTTP_200_OK,
             response_model=TokenResponse)
async def verify_2fa(email: EmailStr, code: str):
    user = await User.find_one(User.email == email)
    if not user or not user.two_fa_code:
        raise HTTPException(status_code=400, detail="2FA not initiated")

    if datetime.utcnow() > user.two_fa_expires_at:
        raise HTTPException(status_code=400, detail="2FA code expired")

    if user.two_fa_code != code:
        raise HTTPException(status_code=400, detail="Invalid 2FA code")

    # Clear 2FA fields
    user.two_fa_code = None
    user.two_fa_expires_at = None
    await user.save()

    tokens = create_tokens(subject=str(user.id),
                           data={"email": user.email,
                                 "name": user.name,
                                 "role": user.role})
    return TokenResponse(access_token=tokens.get("access_token"),
                         refresh_token=tokens.get("refresh_token"),
                         expires_in=settings.jwt_exp_seconds)


@router.post("/refresh")
def refresh_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token: str = credentials.credentials
    return refresh_access_token(token)

@router.get("/me")
async def users_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user


# register_google_endpoints(router)
# register_endpoints(router)