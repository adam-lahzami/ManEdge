import os

from fastapi import FastAPI
from contextlib import asynccontextmanager

from loguru import logger
from pymongo.errors import DuplicateKeyError
from starlette.requests import Request
from starlette.responses import JSONResponse

from minio_client import ensure_bucket
from config import settings, Settings
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from models import Firmware
from routers.firmware import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = AsyncIOMotorClient(settings.mongo_uri)
    firmware_db = client[settings.mongo_db]
    # collection = client[settings.mongo_db][settings.mongo_collection]
    logger.info(f"Connecting to MongoDB at {settings.mongo_uri} and db {settings.mongo_db}")
    await init_beanie(database=firmware_db,
                      document_models=[Firmware],
                      allow_index_dropping=True)
    ensure_bucket()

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
        app = FastAPI(title="Firmware Service",
                      root_path="/firmware",
                      lifespan=lifespan)

        @app.get("/health", tags=["health"])
        async def health_check():
            return {"status": "ok"}

        @app.exception_handler(DuplicateKeyError)
        async def duplicate_key_exception_handler(request: Request, exc: DuplicateKeyError):
            return JSONResponse(
                status_code=409,
                content={"detail": "Duplicate key error: resource already exists"}
            )

        app.include_router(router, tags=["Firmware"])
        return app

def create_app(*args, **kwargs) -> FastAPI:
    logger.debug((args, kwargs))
    environment = os.environ.get("ENVIRONMENT")
    return Application.from_env(environment)()

