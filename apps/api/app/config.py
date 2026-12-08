from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

API_ROOT = Path(__file__).resolve().parent.parent
# apps/api -> repo root locally; resolves to a missing file in the container, where only real variables exist.
ROOT_ENV_FILE = API_ROOT.parent.parent / ".env"


class Settings(BaseSettings):
    """Environment variables win over the root `.env`, which is optional (Cloud Run sets real variables)."""

    model_config = SettingsConfigDict(env_file=ROOT_ENV_FILE, extra="ignore")

    database_url: str
    test_database_url: str | None = None
    anthropic_api_key: SecretStr | None = None
    braintrust_api_key: SecretStr | None = None
    braintrust_project: str = "ai-personal-project"
    app_env: Literal["local", "test", "production"] = "local"
    log_level: str = "INFO"


def secret_value(secret: SecretStr | None) -> str | None:
    """`KEY=` in `.env` reads as an empty secret; treat it as unset."""
    if secret is None:
        return None
    return secret.get_secret_value() or None


@lru_cache
def get_settings() -> Settings:
    # pydantic-settings fills the required fields from the environment, which pyright cannot see.
    return Settings()  # pyright: ignore[reportCallIssue]
