from pydantic import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./local.db"  # change to Postgres in production
    openai_api_key: str | None = None
    allowed_origins: str = "http://localhost:3000"
    sentry_dsn: str | None = None

    class Config:
        env_file = ".env"

@lru_cache
def get_settings() -> "Settings":
    return Settings()

settings = get_settings()