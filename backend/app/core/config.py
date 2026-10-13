from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    app_env: Literal["development", "test", "production"] = "development"
    limited_launch: bool = False

    @field_validator("app_env", mode="before")
    @classmethod
    def normalize_environment(cls, value):
        return value.strip().lower() if isinstance(value,str) else value
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'printeze_shop.db').as_posix()}"
    frontend_origin: str = "http://localhost:3000"
    secret_key: str = "local-only-change-before-deployment"
    storage_backend: Literal["local", "s3"] | None = None
    local_upload_dir: Path = BACKEND_DIR / "local_uploads"
    aws_region: str = "ap-south-1"
    s3_public_bucket: str | None = None
    s3_private_bucket: str | None = None
    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
    razorpay_webhook_secret: str | None = None
    admin_api_key: str = "local-development-admin"
    smtp_host: str | None = None
    support_email: str = "support@printezy.shop"
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str = "support@printezy.shop"
    smtp_from_name: str = "Printezy.shop"
    smtp_use_tls: bool = True
    admin_notification_email: str = "support@printezy.shop"

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    @property
    def active_storage_backend(self) -> Literal["local", "s3"]:
        if self.storage_backend is not None:
            return self.storage_backend
        return "s3" if self.app_env == "production" else "local"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

if settings.database_url.startswith("sqlite"):
    (BACKEND_DIR / "data").mkdir(parents=True, exist_ok=True)
if settings.active_storage_backend == "local":
    settings.local_upload_dir.mkdir(parents=True, exist_ok=True)
