from fastapi import HTTPException, APIRouter
from fastapi.security import HTTPBearer
from starlette.responses import RedirectResponse, JSONResponse

from manedge_auth.config import settings
from manedge_auth.models import User, Location, UserRole, UserAccountStatus

from manedge_auth.oauth_providers import google_authorize_url, google_exchange_code, google_get_userinfo
from manedge_auth.schemas import TokenResponse
from manedge_auth.utils.auth import hash_password
from manedge_auth.utils.jwt_utils import create_access_token, create_tokens
from manedge_auth.utils.passwords import generate_secure_password
from manedge_auth.utils.registration_email import send_registration_email

router = APIRouter(prefix="/google", tags=["Registration"])

security = HTTPBearer(auto_error=False)

@router.get("/login", response_model=None)
async def auth_google_login(state: str = None,
                            ) -> RedirectResponse:
    # return await oauth.google.authorize_redirect(request, GOOGLE_REDIRECT_URI)
    return RedirectResponse(google_authorize_url(state=state))


@router.get("/callback")
async def auth_google_callback(code: str = None):
    if not code:
        raise HTTPException(status_code=400, detail="Missing code")
    token_resp = await google_exchange_code(code)
    access_token = token_resp.get("access_token")
    if not access_token:
        raise HTTPException(status_code=400, detail="Google token exchange failed")
    userinfo = await google_get_userinfo(access_token)
    provider_id = userinfo.get("sub")
    email = userinfo.get("email")
    name = userinfo.get("name")
    family_name = userinfo.get("family_name")
    given_name = userinfo.get("given_name")
    # user = await User.find_one(User.provider == "google", User.provider_id == provider_id)
    user = await User.find_one(User.email == email, )
    if not user:
        temp_password = generate_secure_password()
        hashed = hash_password(temp_password)

        user = User(email=email, name=name, given_name=given_name, family_name=family_name,
                    provider="google", provider_id=provider_id,
                    location=Location(),
                    phone_number=None,
                    role=UserRole.device_user,
                    account_state=UserAccountStatus.active,
                    hashed_password=hashed
                    )

        await user.insert()

        if settings.user_password_required:
            await send_registration_email(user, temp_password)

    tokens = create_tokens(subject=str(user.id),
                           data={"email": user.email,
                                 "name": user.name,
                                 "role": user.role})
    return JSONResponse(TokenResponse(access_token=tokens.get("access_token"),
                                      refresh_token=tokens.get("refresh_token"),
                                      expires_in=settings.jwt_exp_seconds).dict())

    token = create_access_token(subject=str(user.id), data={"email": user.email, "name": user.name})
    return JSONResponse(TokenResponse(access_token=token, expires_in=settings.jwt_exp_seconds).dict())
