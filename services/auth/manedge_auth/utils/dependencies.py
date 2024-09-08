from bson import ObjectId
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from starlette import status

from manedge_auth.models import User
from manedge_auth.schemas import UserResponse
from manedge_auth.utils.jwt_utils import decode_token, security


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
