from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    port: int = 8000
    env: Literal["development", "production"] = "development"
    database_url: str = "sqlite+aiosqlite:///data/zhu_forus.db"
    cors_allowed_origins: str = "*"

    @property
    def cors_origins(self) -> list[str]:
        # Campo str + split, e não list[str]: pydantic-settings exigiria JSON
        # na env var para uma list, e queremos "a.com,b.com".
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]


settings = Settings()
