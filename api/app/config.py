"""Configuração lida do ambiente e do ``.env`` (segredos nunca no código)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# O .env fica na raiz do repositório; assim os comandos funcionam de qualquer diretório.
# No Docker ele não existe e as variáveis vêm do ambiente. utf-8-sig tolera BOM.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8-sig", extra="ignore"
    )

    database_url: str = "postgresql+asyncpg://algelab:algelab@localhost:5432/algelab"
    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = Field(default=60, gt=0)
    # Origens do site que podem chamar a API pelo navegador (JSON no .env).
    cors_origins: list[str] = ["http://localhost:4321", "http://127.0.0.1:4321"]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # jwt_secret vem do ambiente
