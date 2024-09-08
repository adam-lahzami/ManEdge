import os
from pathlib import Path

from loguru import logger
from pydantic_settings import BaseSettings

_BASE_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    admin_email: str = ""
    admin_password: str = ""

    mongo_uri: str = "mongodb://mongo:27017/authdb"
    mongo_db: str = "authdb"

    jwt_secret: str = "manedge"
    jwt_algorithm: str = "HS256"
    jwt_exp_seconds: int = 3600

    device_service_url: str = "http://device-service:8000"
    admin_service_url: str = "http://device-service:8000"
    user_service_url: str = "http://user-service:8000"

    openbao_url: str = "root"
    pki_role: str = "root"

    # openbao_token: str = "root"
    openbao_token_path: str = "/vault/secret/root.token"  # Path to mounted file

    @property
    def openbao_token(self) -> str:
        return Path(self.openbao_token_path).read_text().strip()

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
