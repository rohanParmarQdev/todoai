from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/todoai"
    DATABASE_SYNC_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/todoai"

    # ── App ───────────────────────────────────────────────────────────────────
    APP_NAME: str = "AI Task Intelligence System"
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "change-me-in-production"

    # ── Slack ─────────────────────────────────────────────────────────────────
    SLACK_BOT_TOKEN: str = ""        # xoxb-... bot token (webhooks + public channels)
    SLACK_USER_TOKEN: str = ""       # xoxp-... user token (person-to-person DMs)
    SLACK_SIGNING_SECRET: str = ""

    # ── Gmail ─────────────────────────────────────────────────────────────────
    GMAIL_CLIENT_ID: str = ""
    GMAIL_CLIENT_SECRET: str = ""
    GMAIL_REDIRECT_URI: str = "http://localhost:8000/api/v1/integrations/gmail/callback"
    GMAIL_POLL_INTERVAL_MINUTES: int = 5

    # ── AI Module ─────────────────────────────────────────────────────────────
    AI_EXTRACTOR_TIMEOUT: int = 30

    # ── OpenAI (Whisper transcription) ────────────────────────────────────────
    OPENAI_API_KEY: str = ""

    # ── Audio uploads ─────────────────────────────────────────────────────────
    UPLOAD_DIR: str = "uploads"
    MAX_AUDIO_SIZE_MB: int = 25

    # ── Redis (optional) ──────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379"
    USE_REDIS_QUEUE: bool = False

    model_config = {"env_file": ".env", "case_sensitive": True}


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
