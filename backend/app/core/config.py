from functools import lru_cache
from typing import Annotated

from pydantic import AnyUrl, BeforeValidator, Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


def parse_cors_origins(value: str | list[str]) -> list[str]:
    if isinstance(value, str) and not value.startswith("["):
        return [origin.strip() for origin in value.split(",") if origin.strip()]
    if isinstance(value, list):
        return value
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "AI Carbon Coach"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "carbon_user"
    POSTGRES_PASSWORD: str = "carbon_password"
    POSTGRES_DB: str = "carbon_coach"
    DATABASE_URL: PostgresDsn | str = (
        "postgresql+psycopg://carbon_user:carbon_password@localhost:5432/carbon_coach"
    )

    SECRET_KEY: str = Field(min_length=32, default="change-this-secret-key-before-production")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"

    BACKEND_CORS_ORIGINS: Annotated[list[AnyUrl] | list[str], BeforeValidator(parse_cors_origins)] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    AI_COACH_MAX_ACTIVITIES: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
