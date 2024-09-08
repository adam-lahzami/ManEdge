import uuid
from datetime import datetime, timezone

import jwt
from fastapi.exceptions import HTTPException
from fastapi.security import HTTPBearer
from fastapi.security.utils import get_authorization_scheme_param
from pydantic import BaseModel
from starlette import status
from starlette.requests import Request

class TokenManager:
    def __init__(self, secret_key: str, algorithm: str="") -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm or "HS256"

    def decrypt_token(self, encoded_token: str) -> dict:
        decrypted_token: dict = jwt.decode(encoded_token, self._secret_key, leeway=0, algorithms=[self._algorithm])
        return decrypted_token

    def create_token(self, subject: str) -> str:
        if not subject and not isinstance (subject, str):
            raise TypeError("subject must be a non empty string")
        timestamp = int((datetime.now(timezone.utc)).timestamp())
        jti = str(uuid.uuid4())
        reserved_claims = {"sub": subject, "iat": timestamp,
                           "nbf": timestamp, "jti": jti}
        custom_claims = {"type": "access", "fresh": False}
        data = {**reserved_claims, **custom_claims}
        token: str = jwt.encode(data, self._secret_key, algorithm=self._algorithm)
        return token

class Token(BaseModel):
    token: str
    def get_jwt_subject(self):
        return jwt.decode(self.token, options={"verify_signature": False}).get("sub")

class AuthJWTToken(HTTPBearer):
    def __init__(self, tokens: list[str], admin_tokens: list[str]):
        super().__init__()
        self._valid_tokens = tokens + admin_tokens
        self._invalid_message = "Invalid authentication token"

    async def __call_(self, request: Request):
        authorization = request.headers.get("Authorization")
        scheme, credentials = get_authorization_scheme_param(authorization)
        if not (authorization and scheme and credentials):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authenticated")
        if scheme.lower() != "bearer":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail="Invalid authentication credentials",)
        if credentials not in self._valid_tokens:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=self._invalid_message)
        return Token(token=credentials)

class AuthJWTAdminToken(AuthJWTToken):
    def __init__(self, admin_tokens: list[str]):
        super().__init__([], admin_tokens)
        self._invalid_message = "Admin authentication token required"