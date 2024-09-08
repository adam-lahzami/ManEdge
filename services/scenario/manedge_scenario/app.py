import os
from contextlib import asynccontextmanager

from beanie import init_beanie
from loguru import logger
from pymongo import AsyncMongoClient

from config import Settings, settings
from fastapi import FastAPI
from manedge_scenario.models import Scenario, TimeTrigger, TimePeriod, DeviceStateCondition, DeviceAction
from manedge_scenario.routers import scenario, on_trigger
from manedge_scenario.utils.client_certficate_manager import extract_client_certs


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting scenarios Service...")
    logger.info(f"connecting to {settings.mongo_uri} on {settings.mongo_scenario_db}")

    client = AsyncMongoClient(settings.mongo_uri)
    scenario_db = client[settings.mongo_scenario_db]

    await init_beanie(
        database=scenario_db,
        document_models=[
            Scenario, TimeTrigger, TimePeriod, DeviceStateCondition, DeviceAction
        ]
    )

    await extract_client_certs()

    yield
    logger.info("🛑 Shutting down scenario service...")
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
        app = FastAPI(title="Scenarios service", root_path="/scenario", lifespan=lifespan,)
        app.include_router(scenario.router, tags=["Scenario endpoints"])
        app.include_router(on_trigger.router, tags=["Trigger endpoints"])

        @app.get("/health", tags=["health"])
        async def health_check():
            return {"status": "ok"}

        return app

def create_app(*args, **kwargs) -> FastAPI:
    logger.debug((args, kwargs))
    environment = os.environ.get("ENVIRONMENT")
    return Application.from_env(environment)()
