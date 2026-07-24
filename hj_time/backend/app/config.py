"""Application configuration loaded from env / .env."""
from __future__ import annotations

import os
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

    # 本地 SQLite 文件路径（仅当 database_url 为空时使用）
    db_path: str = ""
    # 完整数据库 URL，优先级高于 db_path。支持 postgresql:// / sqlite:///
    database_url: str = ""
    cors_origin: str = "*"

    @property
    def effective_database_url(self) -> str:
        """优先用 database_url（支持 PostgreSQL），否则走本地 SQLite。"""
        # 允许 CLAUDIAN_DATABASE_URL 或 DATABASE_URL 两种环境变量
        url = self.database_url or os.getenv("DATABASE_URL", "")
        if url:
            # SQLAlchemy 用 postgresql://，但很多平台（如 Heroku/Render）给 postgres://
            if url.startswith("postgres://"):
                url = url.replace("postgres://", "postgresql://", 1)
            return url
        path = self.db_path or _default_db_path()
        return f"sqlite:///{path}"

    # 保留旧属性名兼容（db.py 仍引用 database_url）
    @property
    def database_url_compat(self) -> str:
        return self.effective_database_url


def get_settings() -> Settings:
    return Settings()
