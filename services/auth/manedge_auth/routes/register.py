from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import EmailStr

from manedge_auth.config import settings
from manedge_auth.schemas import UserResponse
from manedge_auth.utils.confirmation_code import assign_confirmation_code, send_confirmation_code_email
from manedge_auth.utils.jwt_utils import decode_token
from bson import ObjectId
from manedge_auth.models import User, UserCreate, Provider, UserRole, UserAccountStatus, \
    UserConfirmationCode
from manedge_auth.utils.auth import hash_password

router = APIRouter(prefix="/register", tags=["Registration"])

security = HTTPBearer(auto_error=False)


async def __get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = await User.get(ObjectId(payload["sub"]))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    user: User = await __get_current_user(credentials)
    return UserResponse(id=str(user.id), email=user.email, name=user.name, provider=user.provider)


async def get_current_admin(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    user: User = await __get_current_user(credentials)
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin role required")
    return user


@router.post("/operator",
             status_code=status.HTTP_201_CREATED,
             # response_model=UserResponse,
             )
async def register_operator(user_request: UserCreate, current_admin: UserResponse = Depends(get_current_admin)):
    existing = await User.find_one(User.email == user_request.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = hash_password(user_request.password)
    user_doc = User(email=user_request.email,
                    name=user_request.name or str(user_request.email).split("@")[0],
                    given_name=user_request.name.given_name,
                    family_name=user_request.name.family_name,
                    provider=Provider.local,
                    role=UserRole.admin,
                    phone_number=user_request.phone_number,
                    gender=user_request.gender,
                    hashed_password=hashed,
                    location=user_request.location,
                    )
    if settings.registration_confirmation_code_required:
        code = await assign_confirmation_code(user_doc)
        await user_doc.insert()

        await send_confirmation_code_email(user_doc, code)
        return {"message": "Confirmation code sent"}
    else:
        user_doc.account_state = UserAccountStatus.active
        await user_doc.insert()
        return UserResponse(id=str(user_doc.id), email=user_doc.email, name=user_doc.name, provider=user_doc.provider)


@router.post("/owner",
             status_code=status.HTTP_201_CREATED,
             # response_model=UserResponse,
             )
async def register_owner(user_request: UserCreate):
    existing = await User.find_one(User.email == user_request.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = hash_password(user_request.password)
    user_doc = User(email=user_request.email,
                    name=user_request.name.name or str(user_request.email).split("@")[0],
                    given_name=user_request.name.given_name,
                    family_name=user_request.name.family_name,
                    location=user_request.location,
                    provider=Provider.local,
                    role=UserRole.device_user,
                    phone_number=user_request.phone_number,
                    gender=user_request.gender,
                    hashed_password=hashed,
                    )

    if settings.registration_confirmation_code_required:
        code = await assign_confirmation_code(user_doc)
        await user_doc.insert()

        await send_confirmation_code_email(user_doc, code)
        return {"message": "Confirmation code sent"}
    else:
        user_doc.account_state = UserAccountStatus.active
        await user_doc.insert()
        return UserResponse(id=str(user_doc.id), email=user_doc.email, name=user_doc.name, provider=user_doc.provider)


@router.post("/verify", status_code=status.HTTP_200_OK)
async def verify_registration(email: EmailStr, code: str):
    user = await User.find_one(User.email == email)
    user_confirmation_code = await UserConfirmationCode.find_one(User.email == email)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user_confirmation_code.confirmation_code != code:
        raise HTTPException(status_code=400, detail="Invalid code")
    if user.account_state != UserAccountStatus.pre_registered:
        raise HTTPException(status_code=400, detail="User already verified")
    if datetime.utcnow() > user_confirmation_code.confirmation_code_expires_at:
        raise HTTPException(status_code=400, detail="Confirmation code expired")

    # ✅ Mark user as registered
    user.account_state = UserAccountStatus.active
    user.confirmation_code = None
    user.confirmation_code_expires_at = None
    await user.save()
    await user_confirmation_code.delete()

    return {"message": "User successfully verified and registered, you're welcome to login"}


# register_google_endpoints(router)
# register_endpoints(router)
