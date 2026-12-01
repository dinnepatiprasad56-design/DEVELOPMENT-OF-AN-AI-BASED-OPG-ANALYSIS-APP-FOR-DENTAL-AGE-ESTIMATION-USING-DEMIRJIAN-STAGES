"""Application configuration for the shared Demirjian OPG analysis FastAPI backend."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed configuration loaded from backend/.env and environment variables."""

    app_name: str = "Demirjian OPG Dental Age Analysis API"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    max_file_size_mb: int = 25

    firebase_project_id: str = "pdd-dental-ai"
    firebase_storage_bucket: str = "pdd-dental-ai.firebasestorage.app"
    google_application_credentials: str = "service-account-key.json"

    local_storage_dir: str = "data/storage"
    temp_dir: str = "temp"
    output_dir: str = "outputs"
    model_weights_path: str = "models/demirjian_stage_classifier.pt"
    detector_weights_path: str = "models/mandibular_tooth_detector.pt"
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://[::1]:5173,"
        "http://localhost:3000,http://localhost:8081"
    )
    cors_origin_regex: str = (
        r"^https?://(localhost|127\.0\.0\.1|\[::1\]|10\.\d+\.\d+\.\d+|"
        r"192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?$"
    )

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    def resolve_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        return path if path.is_absolute() else (BACKEND_ROOT / path)

    @property
    def credentials_path(self) -> Path:
        return self.resolve_path(self.google_application_credentials)

    @property
    def storage_root(self) -> Path:
        p = self.resolve_path(self.local_storage_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def temp_root(self) -> Path:
        p = self.resolve_path(self.temp_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def output_root(self) -> Path:
        p = self.resolve_path(self.output_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def classifier_weights(self) -> Path:
        return self.resolve_path(self.model_weights_path)

    @property
    def detector_weights(self) -> Path:
        return self.resolve_path(self.detector_weights_path)

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
