import httpx
from typing import Dict, Optional

from loguru import logger

from .config import settings
from urllib.parse import urlencode

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

def google_authorize_url(state: Optional[str] = None, scope: str="openid email profile"):
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": scope,
        "access_type": "offline",
        "prompt": "consent",
    }
    if state:
        params["state"] = state

    r = f"{GOOGLE_AUTH_URL}?{urlencode(params)}"
    logger.info(f"Google login redirect url: [{r}]")
    return r

async def google_exchange_code(code: str) -> Dict:
    async with httpx.AsyncClient() as client:
        resp = await client.post(GOOGLE_TOKEN_URL, data={
            "code": code,
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "redirect_uri": settings.google_redirect_uri,
            "grant_type": "authorization_code",
        }, headers={"Accept": "application/json"})
        resp.raise_for_status()
        return resp.json()

async def google_get_userinfo(access_token: str) -> Dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(GOOGLE_USERINFO_URL, headers={
            "Authorization": f"Bearer {access_token}"
        })
        resp.raise_for_status()
        return resp.json()

# Apple placeholders
def apple_authorize_url():
    return "https://appleid.apple.com/auth/authorize?client_id=...&redirect_uri=...&response_type=code"

async def apple_exchange_code(code: str) -> Dict:
    raise NotImplementedError("Apple OAuth not implemented yet")
