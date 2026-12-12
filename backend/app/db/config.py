from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class MongoSettings(BaseSettings):
    """Centralized MongoDB configuration supporting Local MongoDB and MongoDB Atlas."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    MONGODB_URI: str = Field(default="mongodb://127.0.0.1:27017")
    DATABASE_NAME: str = Field(default="circuitrevive_ai")
    MONGODB_MIN_POOL_SIZE: int = Field(default=2, ge=0, le=100)
    MONGODB_MAX_POOL_SIZE: int = Field(default=20, ge=1, le=200)
    MONGODB_SERVER_SELECTION_TIMEOUT_MS: int = Field(default=3000, ge=500, le=30000)


@lru_cache
def get_db_settings() -> MongoSettings:
    return MongoSettings()


db_settings = get_db_settings()
