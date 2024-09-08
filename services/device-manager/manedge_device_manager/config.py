import os
from pathlib import Path

from loguru import logger
from pydantic import HttpUrl
from pydantic_settings import BaseSettings

_BASE_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    mongo_uri: str = "mongodb://mongo:27017/"
    mongo_scenario_db: str = "user_db"
    mongo_device_db: str = "user_db"

    questdb_ingress_host: str = "localhost"
    questdb_ingress_port: int = 9000
    questdb_ingress_protocol: str = "https"
    questdb_http_host: str = "localhost"
    questdb_http_port: int = 9000
    questdb_uri: str = "postgresql+asyncpg://admin:quest@localhost:8812/qdb"
    questdb_table: str = "device_status"
    questdb_conf: str = "http::addr=questdb:9000;"
    questdb_api: str = "http://questdb:9000/exec"


    jwt_secret: str = "manedge"
    jwt_algorithm: str = "HS256"
    jwt_exp_seconds: int = 3600

    device_service_url: str = "http://device-service:8000"
    admin_service_url: str = "http://admin-service:8000"

    mqtt_host: str = "localhost"
    mqtt_port: int = 18495
    mqtt_username: str = "admin"
    mqtt_password: str = ""
    mqtt_tls: int = 0

    mqtt_ca_cert_path: str = "0"
    mqtt_client_cert_path: str = "0"
    mqtt_client_key_path: str = "0"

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
