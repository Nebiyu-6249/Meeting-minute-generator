import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # OpenAI
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_transcribe_model: str = "whisper-1"

    # App
    app_env: str = "dev"
    max_audio_mb: int = 50

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()


def require_openai_key() -> str:
    key = settings.openai_api_key or os.getenv("OPENAI_API_KEY", "")
    if not key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Create a .env file (see .env.example) or export OPENAI_API_KEY."
        )
    return key
