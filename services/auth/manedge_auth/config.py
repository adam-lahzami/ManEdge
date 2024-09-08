import os
from pathlib import Path

from loguru import logger
from pydantic import AnyHttpUrl, Field, EmailStr

from typing import Optional, Literal

from pydantic_settings import BaseSettings

_BASE_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    docs_title: str = "Ark Systems auth service documentation"

    default_admin_email: str = "admin@example.com"
    default_admin_password: str = "change_this"
    default_admin_name: str = "Administrator"

    mongo_uri: str = ""
    mongo_db: str = "manedge"

    jwt_secret: str = "secret"
    jwt_algorithm: str = "HS256"
    jwt_exp_seconds: int = 3600
    jwt_refresh_exp_seconds: int = 3600

    gmail_sender_email: EmailStr = "a@gmail.com"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: Optional[AnyHttpUrl] = None
    gmail_refresh_token: str = ""

    apple_client_id: str = ""
    apple_team_id: str = ""
    apple_key_id: str = ""
    apple_private_key: str = ""
    apple_redirect_uri: str = "http://localhost:8000/auth/apple/callback"


    base_url: Optional[AnyHttpUrl] = None

    registration_confirmation_code_required: bool = 0
    user_password_required: bool = 0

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
