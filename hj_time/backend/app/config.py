"""Application configuration loaded from env / .env."""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_db_path() -> str:
    home = Path.home()
    claudian_dir = home / ".claudian"
    claudian_dir.mkdir(parents=True, exist_ok=True)
    return str(claudian_dir / "claudian.db")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CLAUDIAN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # DEEPSEEK_API_KEY / FEISHU_WEBHOOK_URL are not prefixed (kept as-is for clarity)
    # so we read them via a separate mechanism below.
    db_path: str = ""
    cors_origin: str = "*"

    @property
    def database_url(self) -> str:
        path = self.db_path or _default_db_path()
        return f"sqlite:///{path}"


def get_settings() -> Settings:
    return Settings()
