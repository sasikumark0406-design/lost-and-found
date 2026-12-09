"""Application configuration loaded from environment variables."""

from functools import lru_cache
import os
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


def _is_vercel_runtime() -> bool:
    return bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))


class Settings(BaseSettings):
    """Central configuration for the Lost & Found Detective backend."""

    app_name: str = "The Lost & Found Detective API"
    app_version: str = "0.3.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "https://lost-and-found-frontend-alpha-seven.vercel.app"
    )
    max_upload_size_mb: int = 5
    upload_dir: str = "uploads"

    # Supabase settings (service role key stays strictly server-side)
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "item-images"

    # Pretrained AI models
    clip_model_name: str = "openai/clip-vit-base-patch32"
    text_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    ai_preload_on_startup: bool = False

    # Configurable matching signal weights
    match_weight_image: float = 0.40
    match_weight_text: float = 0.30
    match_weight_location: float = 0.20
    match_weight_time: float = 0.10

    # Configurable location & time decay thresholds
    location_max_distance_km: float = 15.0
    time_max_hours: float = 168.0

    # Part 3 Ownership Verification & Optional Email Notification Settings
    verification_min_match_score: float = 40.0
    verification_pass_threshold: float = 68.0
    verification_manual_review_threshold: float = 45.0
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        """Maximum allowed upload size in bytes."""
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        """Resolved directory path for local upload fallback (uses /tmp on Vercel)."""
        if _is_vercel_runtime():
            return Path("/tmp/uploads")
        base_dir = Path(__file__).resolve().parent.parent
        path = Path(self.upload_dir)
        return path if path.is_absolute() else base_dir / path

    @property
    def supabase_configured(self) -> bool:
        """Return True when Supabase URL and service role key are provided."""
        return bool(self.supabase_url.strip() and self.supabase_service_role_key.strip())

    @property
    def email_configured(self) -> bool:
        """Return True when SMTP credentials are configured for optional email alerts."""
        return bool(self.smtp_host.strip() and self.smtp_from_email.strip())


ALLOWED_IMAGE_CONTENT_TYPES: set[str] = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
}


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
