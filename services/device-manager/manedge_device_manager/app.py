import asyncio
import os
from contextlib import asynccontextmanager

import aiohttp
from loguru import logger
from questdb.ingress import Sender

from config import Settings, settings
from fastapi import FastAPI, HTTPException

from manedge_device_manager.hearbeat import monitor_heartbeats
from manedge_device_manager.mqtt_handler import init_mqtt
from manedge_device_manager.routers import analytics
from manedge_device_manager.utils.client_certficate_manager import extract_client_certs


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting device manager service...")

    await extract_client_certs()

    fast_mqtt = await init_mqtt(app)
    await fast_mqtt.mqtt_startup()
    asyncio.create_task(monitor_heartbeats())
    logger.info("App started")
    yield
    await fast_mqtt.mqtt_shutdown()
    logger.info("🛑 Shutting down device manager service...")


class Application:
    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings

    @classmethod
    def from_env(cls, env_name: str):
        settings = Settings.load(env_name)
        return cls(settings)

    def __call__(self) -> FastAPI:
        app = FastAPI(title="Device manager service", root_path="/device_manager", lifespan=lifespan,)
        logger.info("Including app routers")
        app.include_router(analytics.router, tags=["Device manager endpoints"])

        @app.get("/health", tags=["health"])
        async def health_check():
            return {"status": "ok"}

        return app

def create_app(*args, **kwargs) -> FastAPI:
    logger.debug((args, kwargs))
    environment = os.environ.get("ENVIRONMENT")
    return Application.from_env(environment)()
