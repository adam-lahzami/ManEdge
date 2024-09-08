from fastapi import HTTPException
from starlette import status
from starlette.responses import RedirectResponse

from manedge_auth.oauth_providers import apple_authorize_url

def register_endpoints(router):
    @router.get("/apple/login", status_code=status.HTTP_501_NOT_IMPLEMENTED)
    async def auth_apple_login():
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED,
                            detail="Apple login not supported yet")
        return RedirectResponse(apple_authorize_url())


    @router.get("/apple/callback", status_code=status.HTTP_501_NOT_IMPLEMENTED)
    async def auth_apple_callback(code: str = None):
        raise HTTPException(status_code=501, detail="Apple OAuth not configured yet")
