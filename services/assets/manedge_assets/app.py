import os
from contextlib import asynccontextmanager
from pathlib import Path

from loguru import logger
from starlette.middleware.gzip import GZipMiddleware
from starlette.staticfiles import StaticFiles

from config import Settings, settings
from fastapi import FastAPI
from routers import mobile
from manedge_assets.routers import mobile


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting assets Service...")
    yield
    logger.info("🛑 Shutting down assets Service...")


class Application:
    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings

    @classmethod
    def from_env(cls, env_name: str):
        settings = Settings.load(env_name)
        return cls(settings)

    def __call__(self) -> FastAPI:
        app = FastAPI(title="Assets Service", root_path="/assets", lifespan=lifespan,)
        app.include_router(mobile.router, tags=["Mobile assets"])

        app.add_middleware(GZipMiddleware, minimum_size=1000)

        logger.info(f"Mounting assets server  app for directory {Path(settings.mobile_assets_dir)}...")
        app.mount("/static", StaticFiles(directory=Path(settings.mobile_assets_dir)), name="icons")

        @app.get("/health", tags=["health"])
        async def health_check():
            return {"status": "ok"}

        return app

def create_app(*args, **kwargs) -> FastAPI:
    logger.debug((args, kwargs))
    environment = os.environ.get("ENVIRONMENT")
    return Application.from_env(environment)()
