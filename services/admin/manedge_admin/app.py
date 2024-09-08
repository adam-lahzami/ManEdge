import os
from contextlib import asynccontextmanager

from loguru import logger

from config import Settings
from fastapi import FastAPI
from routers import device, owners, device_registration


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield

class Application:
    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings

    @classmethod
    def from_env(cls, env_name: str):
        settings = Settings.load(env_name)
        return cls(settings)

    def __call__(self) -> FastAPI:
        app = FastAPI(title="Admin Service", root_path="/admin", lifespan=lifespan,
                      # openapi_url=f"/openapi.json",
                      # docs_url=f"/docs",
                      # redoc_url=f"/redoc",
                      )
        app.include_router(device.router, tags=["Device Info"])
        app.include_router(owners.router, tags=["Device owners management"])
        app.include_router(device_registration.router, tags=["Device registration"])

        @app.get("/health", tags=["health"])
        async def health_check():
            return {"status": "ok"}
        #
        # @app.get("/info/", tags=["health"])
        # async def info():
        #     return {"settings": self.settings.model_dump(), }

        return app

def create_app(*args, **kwargs) -> FastAPI:
    logger.debug((args, kwargs))
    environment = os.environ.get("ENVIRONMENT")
    return Application.from_env(environment)()
