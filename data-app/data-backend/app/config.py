
from functools import lru_cache
from typing import Union
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    environment: str = Field(default="dev", alias="ENVIRONMENT")
    motherduck_token: str = Field(alias="MOTHERDUCK_TOKEN")
    database_name: str = Field(default="sports_analytics_dev", alias="DATABASE_NAME")
    api_v1_prefix: str = Field(default="/api", alias="API_V1_PREFIX")
    log_level: str = Field(default="info", alias="LOG_LEVEL")

    # API path prefix
    api_v1_prefix: str = Field(default="/api", alias="API_V1_PREFIX")

    @property
    def motherduck_connection_string(self) -> str:
        """Get MotherDuck connection string."""
        return f"md:{self.database_name}?motherduck_token={self.motherduck_token}"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
