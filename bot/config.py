from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str = Field(alias="BOT_TOKEN")
    admin_ids: str = Field(default="", alias="ADMIN_IDS")
    database_url: str = Field(
        default="sqlite+aiosqlite:///shop.db",
        alias="DATABASE_URL",
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def admins(self) -> set[int]:
        return {
            int(admin_id.strip())
            for admin_id in self.admin_ids.split(",")
            if admin_id.strip().isdigit()
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
