"""Environment configuration for Cordon."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}


# Stable ephemeral fallback for local dev/tests; set JWT_SECRET in production.
_DEV_JWT_FALLBACK = secrets.token_urlsafe(32)


class Settings:
    def __init__(self) -> None:
        self.app_name = "Cordon"
        self.database_url = os.getenv(
            "DATABASE_URL", f"sqlite:///{BACKEND_DIR / 'cordon.db'}"
        )
        self.cors_origins = [
            o.strip()
            for o in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
            if o.strip()
        ]
        self.cookie_name = "cordon_session"
        self.cookie_secure = _bool("COOKIE_SECURE", False)
        self.session_hours = int(os.getenv("SESSION_HOURS", "24"))
        self.jwt_secret = os.getenv("JWT_SECRET", "") or _DEV_JWT_FALLBACK
        self.jwt_algorithm = "HS256"
        self.reset_token_minutes = int(os.getenv("RESET_TOKEN_MINUTES", "30"))
        self.max_body_bytes = int(os.getenv("MAX_BODY_BYTES", str(1024 * 1024)))
        self.model_artifact = Path(
            os.getenv("MODEL_ARTIFACT", PROJECT_ROOT / "ml" / "artifacts" / "phishing_model_v1.joblib")
        )
        self.rf_model_artifact = Path(
            os.getenv("RF_MODEL_ARTIFACT", PROJECT_ROOT / "ml" / "artifacts" / "phishing_rf_v2.joblib")
        )
        self.metrics_report = Path(
            os.getenv("METRICS_REPORT", PROJECT_ROOT / "ml" / "artifacts" / "metrics_v2.json")
        )
        self.url_model_artifact = Path(
            os.getenv("URL_MODEL_ARTIFACT", PROJECT_ROOT / "ml" / "artifacts" / "url_model_v1.joblib")
        )
        self.network_model_artifact = Path(
            os.getenv("NETWORK_MODEL_ARTIFACT", PROJECT_ROOT / "ml" / "artifacts" / "network_model_v1.joblib")
        )
        self.malware_model_artifact = Path(
            os.getenv("MALWARE_MODEL_ARTIFACT", PROJECT_ROOT / "ml" / "artifacts" / "malware_model_v1.joblib")
        )
        self.legacy_metrics_report = PROJECT_ROOT / "ml" / "artifacts" / "metrics_v1.json"
        self.seed_admin_email = os.getenv("SEED_ADMIN_EMAIL", "admin@cordon.example")
        self.seed_admin_password = os.getenv("SEED_ADMIN_PASSWORD", "")
        self.rate_limit_auth = os.getenv("RATE_LIMIT_AUTH", "60/minute")
        self.rate_limit_analysis = os.getenv("RATE_LIMIT_ANALYSIS", "120/minute")
        self.max_message_length = 10000
        self.environment = os.getenv("ENVIRONMENT", "development")
        self.dataset_storage_dir = Path(
            os.getenv("DATASET_STORAGE_DIR", BACKEND_DIR / "storage" / "datasets")
        )
        self.model_versions_dir = Path(
            os.getenv("MODEL_VERSIONS_DIR", PROJECT_ROOT / "ml" / "artifacts" / "versions")
        )
        self.max_dataset_bytes = int(os.getenv("MAX_DATASET_BYTES", str(5 * 1024 * 1024)))
        self.bundled_datasets_dir = Path(
            os.getenv("BUNDLED_DATASETS_DIR", PROJECT_ROOT / "ml" / "bundled_datasets")
        )
        self.max_detection_rows = int(os.getenv("MAX_DETECTION_ROWS", "500"))
        self.rate_limit_detection = os.getenv("RATE_LIMIT_DETECTION", "60/minute")
        self.auto_retrain_on_drift = _bool("AUTO_RETRAIN_ON_DRIFT", False)
        self.malware_hash_blocklist = os.getenv("MALWARE_HASH_BLOCKLIST", "")
        self.hash_lookup_url = os.getenv("HASH_LOOKUP_URL", "")
        self.hash_lookup_token = os.getenv("HASH_LOOKUP_TOKEN", "")
        self.hash_lookup_timeout = float(os.getenv("HASH_LOOKUP_TIMEOUT", "5"))
        self.max_hash_file_bytes = int(os.getenv("MAX_HASH_FILE_BYTES", str(5 * 1024 * 1024)))

    @property
    def expose_dev_reset_token(self) -> bool:
        return self.environment in {"development", "test"}


settings = Settings()
