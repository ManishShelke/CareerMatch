"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_IS_VERCEL = bool(os.environ.get("VERCEL"))
_DEFAULT_DB_URL = "sqlite:////tmp/careermatch.db" if _IS_VERCEL else "sqlite:///./careermatch.db"
_DEFAULT_UPLOAD_DIR = "/tmp/careermatch_resumes" if _IS_VERCEL else "./storage/resumes"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Core
    app_env: str = "development"
    debug: bool = True
    app_name: str = "CareerMatch AI"

    # Security & Auth
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    access_token_expire_minutes: int = 1440
    cookie_name: str = "careermatch_session"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    password_reset_expire_minutes: int = 30

    # Database
    database_url: str = _DEFAULT_DB_URL

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Uploads
    upload_dir: str = _DEFAULT_UPLOAD_DIR
    max_upload_size_mb: int = 10

    # Rate Limiting
    rate_limit_requests_per_minute: int = 120
    auth_rate_limit_per_minute: int = 20

    # Matching Weights (configurable initial defaults, not hiring predictors)
    match_weight_skills: float = 0.35
    match_weight_semantic: float = 0.25
    match_weight_experience: float = 0.15
    match_weight_role: float = 0.10
    match_weight_education: float = 0.05
    match_weight_preferences: float = 0.10
    best_match_min_score: float = 45.0
    embedding_model: str = "all-MiniLM-L6-v2"
    use_local_embeddings: bool = True

    # Optional LLM Adapter
    llm_provider: str = "none"  # none | openai_compatible | anthropic | gemini
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_timeout_seconds: int = 45

    # Job Discovery & Scraping
    job_scraper_user_agent: str = (
        "CareerMatchAI-JobDiscovery/1.0 (+https://careermatch.local/about)"
    )
    job_scraper_timeout_seconds: int = 15
    job_scraper_rate_limit_seconds: float = 1.0
    job_stale_after_days: int = 14
    job_expire_after_days: int = 45
    enable_background_refresh: bool = False
    job_refresh_interval_hours: int = 12
    playwright_enabled: bool = False

    # Search Provider Adapter
    search_provider: str = "none"  # none | brave | serpapi | tavily | google_cse
    search_api_key: str = ""
    google_cse_id: str = ""

    # SMTP (optional password reset email)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@careermatch.local"
    frontend_url: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def normalized_weights(self) -> dict[str, float]:
        raw = {
            "skills": max(0.0, self.match_weight_skills),
            "semantic": max(0.0, self.match_weight_semantic),
            "experience": max(0.0, self.match_weight_experience),
            "role": max(0.0, self.match_weight_role),
            "education": max(0.0, self.match_weight_education),
            "preferences": max(0.0, self.match_weight_preferences),
        }
        total = sum(raw.values())
        if total <= 0:
            return {
                "skills": 0.35,
                "semantic": 0.25,
                "experience": 0.15,
                "role": 0.10,
                "education": 0.05,
                "preferences": 0.10,
            }
        return {k: v / total for k, v in raw.items()}

    @property
    def is_llm_configured(self) -> bool:
        return (
            self.llm_provider.lower() not in ("", "none")
            and bool(self.llm_api_key.strip())
        )

    @property
    def is_search_configured(self) -> bool:
        return (
            self.search_provider.lower() not in ("", "none")
            and bool(self.search_api_key.strip())
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
