"""Application settings — loaded from environment variables / .env file."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration read from environment variables."""

    # ── Application ──────────────────────────────────────────────────────────
    APP_NAME: str = "Document Management Platform"
    DEBUG: bool = False
    LOG_LEVEL: str = "info"

    # ── PostgreSQL ───────────────────────────────────────────────────────────
    POSTGRES_USER: str = "docmgmt"
    POSTGRES_PASSWORD: str = "docmgmt_secret_2024"
    POSTGRES_DB: str = "docmgmt"
    POSTGRES_HOST: str = "db"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str = (
        "postgresql+asyncpg://docmgmt:docmgmt_secret_2024@db:5432/docmgmt"
    )

    # ── Redis / Celery ───────────────────────────────────────────────────────
    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/1"
    CELERY_TASK_ALWAYS_EAGER: bool = False

    # ── Gemini Embedding ─────────────────────────────────────────────────────
    GEMINI_API_KEY: str = ""
    EMBEDDING_MODEL: str = "text-embedding-004"
    EMBEDDING_DIMENSION: int = 768

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def sync_database_url(self) -> str:
        """Return a synchronous database URL (for Alembic / Celery)."""
        return self.DATABASE_URL.replace(
            "postgresql+asyncpg", "postgresql+psycopg2"
        )


settings = Settings()
