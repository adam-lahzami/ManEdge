import os
from pathlib import Path

from loguru import logger
from pydantic import HttpUrl
from pydantic_settings import BaseSettings

_BASE_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    app_name: str = "Firmware Service"

    mongo_uri: str = "mongodb://mongo:27017/device_db"
    mongo_db: str = "device_db"

    jwt_secret: str = "secret"
    jwt_algorithm: str = "HS256"
    jwt_exp_seconds: int = 3600

    device_service_url: str = "http://device-service:8000"
    firmware_service_url: str = "http://firmware-service:8000"

    minio_endpoint: HttpUrl = "http://localhost:9000"
    minio_external_url: HttpUrl = "http://localhost:9000"
    minio_access_key: str = ""
    minio_secret_key: str = ""
    minio_bucket: str = "firmware"

    class Config:
        # env_file = ".env"
        extra = "ignore"

    @classmethod
    def get_env_file(cls, environment_name="dev", base_dir=None):
        if not base_dir:
            base_dir = _BASE_DIR
        return str(base_dir / "environments" / f"{environment_name}.env")

    @classmethod
    def load(cls, environment_name="dev", base_dir=None):
        logger.info(f"Loading environment {environment_name}")
        if not base_dir:
            base_dir = _BASE_DIR
        return cls(_env_file=cls.get_env_file(environment_name, base_dir))

logger.info(f"Should load app environment {os.environ.get('ENVIRONMENT')}")

settings = Settings.load(os.environ.get("ENVIRONMENT"))
