from beanie import PydanticObjectId
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from loguru import logger

from config import settings

security = HTTPBearer()


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing credentials"
        )
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid token")
    return payload


async def valid_user(payload=Depends(verify_token)):
    try:
        user_id = PydanticObjectId(payload["sub"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Invalid user id {payload}")
    return user_id


async def valid_admin(payload=Depends(verify_token)):
    try:
        user_id = PydanticObjectId(payload["sub"])
        logger.info(f"Admin registering device {payload}")
        is_admin = payload["role"] == "admin"
        if not is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid token, not an admin")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Invalid user id {payload}")
    return user_id
