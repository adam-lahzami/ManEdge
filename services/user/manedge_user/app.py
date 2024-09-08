import os
import ssl
import sys
from contextlib import asynccontextmanager

from aiomqtt import Client
from beanie import init_beanie
from loguru import logger
from pymongo import AsyncMongoClient

from config import Settings, settings
from fastapi import FastAPI
from routers import device
from manedge_user.models import Owner, Device, Room, Space
from manedge_user.routers import spaces, rooms, owner, admin
from manedge_user.utils.client_certficate_manager import extract_client_certs
from manedge_user.utils.minio_client import ensure_bucket


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting user Service...")
    logger.info(f"connecting to {settings.mongo_uri} on settings.mongo_db")

    client = AsyncMongoClient(settings.mongo_uri)

    logger.info("connecting to mqtt broker")
    logger.info(f"{settings.mqtt_client_cert_path}")
    logger.info(f"{settings.mqtt_client_cert}")
    logger.info(f"{settings.mqtt_client_key_path}")
    logger.info(f"{settings.mqtt_client_key}")
    logger.info(f"{settings.mqtt_ca_cert_path}")
    logger.info(f"{settings.mqtt_ca_cert}")

    mqtt_client_tls_context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
    mqtt_client_tls_context.load_verify_locations(cafile=settings.mqtt_ca_cert_path)
    mqtt_client_tls_context.load_cert_chain(
        certfile=settings.mqtt_client_cert_path,
        keyfile=settings.mqtt_client_key_path
    )
    mqtt_client_tls_context.check_hostname = False

    await init_beanie(database=client[settings.mongo_users_db], document_models=[Owner])
    await init_beanie(database=client[settings.mongo_device_db],
                      document_models=[Device, Room, Space])
    await extract_client_certs()
    ensure_bucket()

    async with Client(
            hostname=settings.mqtt_host,
            port=settings.mqtt_port,
            tls_context=mqtt_client_tls_context
        ) as mqtt_client:
        app.state.mqtt_client = mqtt_client

        yield

    logger.info("🛑 Shutting down user Service...")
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
        app = FastAPI(title="Device User Service", root_path="/user", lifespan=lifespan,)
        app.include_router(admin.router, tags=["Admin accessible endpoints"])
        app.include_router(device.router, tags=["User device management"])
        app.include_router(owner.router, tags=["Owner management"])
        app.include_router(rooms.router, tags=["Room management"])
        app.include_router(spaces.router, tags=["Space management"])

        @app.get("/health", tags=["health"])
        async def health_check():
            return {"status": "ok"}

        return app

def create_app(*args, **kwargs) -> FastAPI:
    logger.debug((args, kwargs))
    environment = os.environ.get("ENVIRONMENT")
    return Application.from_env(environment)()
