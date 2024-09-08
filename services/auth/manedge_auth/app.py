import os
from contextlib import asynccontextmanager

from beanie import init_beanie
from fastapi import FastAPI
from pymongo import AsyncMongoClient

from manedge_auth.config import Settings, settings
from loguru import logger

from manedge_auth.models import User, UserRole, Location
from manedge_auth.routes import register, reset_password, login, two_fa, confirmation_code, admin, google
from manedge_auth.utils.auth import hash_password

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting Auth Service...")
    logger.info(f"connecting to {settings.mongo_uri} on settings.mongo_db")

    client = AsyncMongoClient(settings.mongo_uri)
    await init_beanie(database=client[settings.mongo_db], document_models=[User])

    # --- Default admin creation ---
    admin_email = settings.default_admin_email
    existing_admin = await User.find_one(User.email == admin_email)
    if not existing_admin:
        logger.info(f"Creating default admin user: {admin_email}")
        admin_user = User(
            email=admin_email,
            name=settings.default_admin_name,
            given_name="",
            family_name="",
            provider="local",
            location=Location(),
            provider_id=None,
            role=UserRole.admin,
            hashed_password=hash_password(settings.default_admin_password)
        )
        await admin_user.insert()
    else:
        logger.info(f"Default admin already exists: {admin_email}")

    yield
    logger.info("🛑 Shutting down Auth Service...")
    await client.close()

class Application:
    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings

    @classmethod
    def from_env(cls, env_name: str):
        settings = Settings.load(env_name)
        return cls(settings)

    def __call__(self) -> FastAPI:
        app = FastAPI(title="Authentication Service",
                      root_path="/auth",
                      lifespan=lifespan)

        app.include_router(login.router, tags=["Login", "Registration"])
        app.include_router(register.router, tags=["Registration"])
        app.include_router(reset_password.router, tags=["Reset Password"])
        app.include_router(two_fa.router, tags=["two_fa"])
        app.include_router(confirmation_code.router, tags=["confirmation_code"])
        app.include_router(admin.router, tags=["Admin"])
        app.include_router(google.router, tags=["Google"])

        @app.get("/health", tags=["health"])
        async def health_check():
            return {"status": "ok"}

        # @app.get("/docs", include_in_schema=False)
        # async def get_docs(request: Request,
        #                    # user: User = Depends(security),
        #                    ):
        #     r= get_swagger_ui_html(openapi_url=request.scope.get("root_path")+"/openapi.json", title=settings.docs_title)
        #     print(request.scope.get("root_path"), r)
        #     r2 = get_swagger_ui_html(openapi_url="/openapi.json", title=settings.docs_title)
        #     return r

        return app


def create_app(*args, **kwargs) -> FastAPI:
    logger.debug((args, kwargs))
    environment = os.environ.get("ENVIRONMENT")
    return Application.from_env(environment)()