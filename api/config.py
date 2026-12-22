import sys
from typing import Literal

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str = Field(min_length=32)
    access_token_minutes: int = 15
    sql_echo: bool = False
    env: Literal["development", "production"] = "development"
    frontend_origin: str = "http://localhost:3000"
    graphql_introspection: bool = True
    admin_email: str | None = None
    admin_password: str | None = None
    video_dir: str = "/data/videos"
    max_video_mb: int = 50
    ai_mode: Literal["mock", "live"] = "mock"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 256
    search_min_score: float = 0.25
    ai_requests_per_minute: int = Field(default=10, ge=1)

    @property
    def production(self) -> bool:
        return self.env == "production"


try:
    settings = Settings()
except ValidationError as exc:
    fields = ", ".join(str(error["loc"][0]).upper() for error in exc.errors())
    sys.exit(f"Configuration error: check the environment variables {fields}")
