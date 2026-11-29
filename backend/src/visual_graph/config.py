from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables and ``.env``.

    Field names map to upper-case environment variables (``api_port`` ->
    ``API_PORT``). Invalid values raise ``pydantic.ValidationError`` when the
    settings are loaded, which stops the application at startup. See
    ``.env.example`` for the full list.
    """

    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    app_name: str = "VisualGraph"
    app_env: Literal["development", "test", "production"] = "development"
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8000, ge=1, le=65535)
    api_reload: bool = False

    upload_dir: Path = Path("data/uploads")
    max_upload_mb: int = Field(default=10, gt=0, le=100)

    # Geometric relation thresholds (technical report, "Parâmetros do motor geométrico").
    relation_near_threshold: float = Field(default=0.18, ge=0, le=1)
    relation_iou_threshold: float = Field(default=0.10, gt=0, le=1)
    relation_direction_margin: float = Field(default=0.05, ge=0, lt=1)
    relation_containment_threshold: float = Field(default=0.90, gt=0, le=1)

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: SecretStr | None = None
    neo4j_database: str = "neo4j"
    neo4j_connection_timeout: float = Field(default=5.0, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
