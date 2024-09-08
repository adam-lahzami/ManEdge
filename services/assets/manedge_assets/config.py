import os
from pathlib import Path

from loguru import logger
from pydantic_settings import BaseSettings

_BASE_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    jwt_secret: str = "manedge"
    jwt_algorithm: str = "HS256"
    jwt_exp_seconds: int = 3600

    device_service_url: str = "http://device-service:8000"
    admin_service_url: str = "http://admin-service:8000"
    assets_service_external_url: str = "http://assets-service:8000"

    mobile_assets_dir: str = "missing_path"

    @property
    def mqtt_ca_cert(self) -> str:
        return Path(self.mqtt_ca_cert_path).read_text().strip()

    @property
    def mqtt_client_cert(self) -> str:
        return Path(self.mqtt_client_cert_path).read_text().strip()

    @property
    def mqtt_client_key(self) -> str:
        return Path(self.mqtt_client_key_path).read_text().strip()

    class Config:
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
