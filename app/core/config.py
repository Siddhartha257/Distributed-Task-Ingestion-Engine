import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "OmniDoc AI"
    VERSION: str = "1.0.0"
    ENV: str = "development"
    API_V1_STR: str = "/api/v1"

    STORAGE_DIR: str = "./storage/uploads"
    GCS_BUCKET_NAME: str = ""

    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "omnidoc_db"

    REDIS_URL: str = "redis://localhost:6379/0"
    GEMINI_API_KEY: str = ""

    CORS_ORIGINS: List[str] = ["*"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()