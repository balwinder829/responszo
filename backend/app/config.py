"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for Meta WhatsApp Cloud API, database, and LLM provider."""

    app_name: str = "Multi-Brand WhatsApp Bot"
    database_path: str = "chatbot.db"

    meta_verify_token: str = "my_verify_token_change_me"
    meta_access_token: str = ""
    meta_api_version: str = "v21.0"

    llm_provider: str = "local"  # "local" | "gemini" | "openai"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
