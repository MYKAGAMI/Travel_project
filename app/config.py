from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment or .env file."""

    # DeepSeek (OpenAI-compatible API)
    deepseek_api_key: str
    deepseek_base_url: str | None = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # Frontend origins for CORS (e.g., local static server)
    cors_allow_origins: list[str] = ["http://localhost:4173", "http://127.0.0.1:4173"]

    # Database & auth
    database_url: str = "sqlite:///./app.db"
    jwt_secret_key: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    default_lang: str = "ja"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance; raises a clear error when key is missing."""
    settings = Settings()  # type: ignore[arg-type]
    if not settings.deepseek_api_key:
        raise ValueError("未找到 DEEPSEEK_API_KEY，请检查 .env 或环境变量。")
    return settings
