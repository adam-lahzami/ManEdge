from datetime import datetime, timedelta
from typing import Annotated

from fastapi import Depends
from jose import jwt, ExpiredSignatureError
from jwt import PyJWTError

from manedge_auth.config import settings

from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

router = APIRouter()
security = HTTPBearer()

def refresh_access_token(token: str):
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = payload.pop("sub", None)
        if not user_id:
            raise HTTPException(status_code=403, detail="Invalid refresh token")
        return create_tokens(user_id, payload, settings.jwt_exp_seconds)
    except ExpiredSignatureError:
        raise HTTPException(status_code=403, detail="Refresh token expired")
    except PyJWTError:
        raise HTTPException(status_code=403, detail="Invalid refresh token")

def create_access_token(subject: str, data: dict = None, expires_delta: timedelta = timedelta(hours=1)):
    payload = {"sub": subject}
    if data:
        payload.update(data)
    expire = datetime.utcnow() + timedelta(seconds=settings.jwt_exp_seconds)
    payload.update({"exp": expire})
    encoded = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return encoded

def create_tokens(subject: str, data: dict = None, expires_delta: timedelta = timedelta(hours=1)):
    expire = datetime.utcnow() + timedelta(seconds=settings.jwt_exp_seconds)
    refresh_expire = datetime.utcnow() + timedelta(seconds=settings.jwt_refresh_exp_seconds)

    access_payload = {"sub": subject, "exp": expire, **(data if data else {})}
    refresh_payload = {"sub": subject, "exp": refresh_expire, **(data if data else {})}

    access_token = jwt.encode(access_payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    refresh_token = jwt.encode(refresh_payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return {"access_token": access_token,"refresh_token": refresh_token}

def decode_token(token: str):
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except Exception:
        return None


# def create_refresh_token(username: str, user_id: int, expires_delta: timedelta):
#     return create_access_token(username, user_id, expires_delta)

# def token_expired(token: Annotated[str, Depends(oauth_bearer)]):
#     try:
#         payload = decode_token(token)
#         if not datetime.fromtimestamp(payload.get('exp'), UTC) > datetime.now(UTC):
#             return True
#         return False
#
#     except JWTError:
#         raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate user.")