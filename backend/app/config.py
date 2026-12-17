"""Environment configuration. No credentials are hardcoded."""

from functools import lru_cache
import os
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND_ROOT.parent / ".env", BACKEND_ROOT / ".env"),
        env_prefix="OASISGUARD_",
        extra="ignore",
    )

    database_path: Path = BACKEND_ROOT / "data" / "oasisguard.db"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    open_meteo_base_url: str = "https://api.open-meteo.com"
    supabase_url: str | None = None
    supabase_key: str | None = None

    # Cloud deployment security & public demo isolation (safe defaults for local dev)
    internal_api_token: str | None = None
    session_secret: str | None = None
    public_demo_mode: bool = False
    demo_read_only_farms: bool = False
    public_demo_write_rate_limit_rpm: int = 30
    public_demo_session_mint_rpm: int = 20

    # Anonymous Milestone 3 feedback (durable external sink + admin-protected export)
    feedback_webhook_url: str | None = None
    feedback_form_url: str | None = None
    feedback_admin_token: str | None = None
    feedback_supabase_url: str | None = None
    feedback_supabase_key: str | None = None
    feedback_supabase_table: str = "feedback_submissions"

    # LLM / OasisGuard Copilot settings (all loaded from environment; never hardcoded)
    llm_provider: str = "gemini"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    gemini_fallback_model: str | None = "gemini-3.1-flash-lite"
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    llm_timeout_seconds: float = 25.0
    llm_rate_limit_rpm: int = 20
    llm_max_context_chars: int = 12000
    llm_max_history_turns: int = 8
    llm_max_question_chars: int = 1500

    # Optional Gemini Text-to-Speech settings (disabled by default; never enables paid billing)
    tts_enabled: bool = False
    gemini_tts_model: str = "gemini-3.8-flash-lite-tts"
    gemini_tts_fallback_model: str | None = "gemini-3.1-flash-tts-preview"
    gemini_tts_voice_en: str = "Charon"
    gemini_tts_voice_ar: str = "Charon"
    tts_timeout_seconds: float = 30.0
    tts_max_retries: int = 1
    tts_retry_max_wait_seconds: float = 4.0
    tts_rate_limit_rpm: int = 12
    tts_max_chars: int = 900
    tts_cache_max_entries: int = 48

    @field_validator(
        "supabase_url",
        "supabase_key",
        "gemini_api_key",
        "internal_api_token",
        "session_secret",
        "feedback_webhook_url",
        "feedback_form_url",
        "feedback_admin_token",
        "feedback_supabase_url",
        "feedback_supabase_key",
        mode="before",
    )
    @classmethod
    def blank_secret(cls, value: str | None) -> str | None:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return value.strip()

    @field_validator("database_path", mode="before")
    @classmethod
    def resolve_database_path(cls, value: str | Path) -> Path:
        path = Path(value)
        if not path.is_absolute():
            path = BACKEND_ROOT / path
        return path

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    def resolve_gemini_api_key(self) -> str | None:
        """Resolve Gemini API key from OASISGUARD_GEMINI_API_KEY or GEMINI_API_KEY env vars."""
        if self.gemini_api_key:
            return self.gemini_api_key
        for env_name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            val = os.getenv(env_name)
            if val and val.strip():
                return val.strip()
        return None


@lru_cache
def get_settings() -> Settings:
    return Settings()
