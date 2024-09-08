import os

from fastapi import FastAPI
from contextlib import asynccontextmanager

from loguru import logger
from starlette import status

from manedge_device.routers import devices
from manedge_device.config import settings, Settings
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from models import Device

@asynccontextmanager
async def lifespan(app: FastAPI):
    client = AsyncIOMotorClient(settings.mongo_uri)
    db = client[settings.mongo_db]
    await init_beanie(database=db, document_models=[Device])
    yield
    client.close()


class Application:
    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings

    @classmethod
    def from_env(cls, env_name: str):
        settings = Settings.load(env_name)
        return cls(settings)

    def __call__(self) -> FastAPI:
        app = FastAPI(title="Device Service",
                      root_path="/device",
                      lifespan=lifespan)

        @app.get("/health", tags=["health"])
        async def health_check():
            return {"status": "ok"}
        devices.attach_routes(app)

        return app

def create_app(*args, **kwargs) -> FastAPI:
    logger.debug((args, kwargs))
    environment = os.environ.get("ENVIRONMENT")
    return Application.from_env(environment)()
