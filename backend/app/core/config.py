from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded exclusively from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "LocalLift API"
    APP_ENV: Literal["development", "staging", "production", "test"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str | None = None

    JWT_SECRET_KEY: str | None = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    COOKIE_DOMAIN: str | None = None
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    COOKIE_SECURE: bool | None = None

    ACCESS_COOKIE_NAME: str = "ll_access_token"
    REFRESH_COOKIE_NAME: str = "ll_refresh_token"
    CSRF_COOKIE_NAME: str = "ll_csrf_token"
    CSRF_HEADER_NAME: str = "X-CSRF-Token"

    AUTH_RATE_LIMIT_PER_MINUTE: int = 20
    AUTH_RATE_LIMIT_ENABLED: bool = True

    EMAIL_VERIFICATION_EXPIRE_HOURS: int = 24
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30

    CORS_ORIGINS: str = "http://localhost:3000"
    FRONTEND_URL: str = "http://localhost:3000"

    AI_PROVIDER: Literal["none", "gemini", "openai"] = "none"
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    AI_REQUEST_TIMEOUT_SECONDS: int = 25
    AI_RATE_LIMIT_PER_MINUTE: int = 10
    AI_MONTHLY_LIMIT: int = 100

    STORAGE_PROVIDER: Literal["local", "cloudinary"] = "local"
    UPLOAD_DIR: str = "uploads"
    MAX_LOGO_UPLOAD_BYTES: int = 2 * 1024 * 1024
    CLOUDINARY_CLOUD_NAME: str | None = None
    CLOUDINARY_API_KEY: str | None = None
    CLOUDINARY_API_SECRET: str | None = None

    EMAIL_PROVIDER: Literal["console", "smtp"] = "console"
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    EMAIL_FROM: str = "no-reply@locallift.in"

    PAYMENT_PROVIDER: Literal["none", "razorpay"] = "none"
    RAZORPAY_KEY_ID: str | None = None
    RAZORPAY_KEY_SECRET: str | None = None
    RAZORPAY_WEBHOOK_SECRET: str | None = None
    SUBSCRIPTION_GRACE_DAYS: int = 5
    SUBSCRIPTION_PERIOD_DAYS: int = 30

    @field_validator(
        "DATABASE_URL",
        "JWT_SECRET_KEY",
        "COOKIE_DOMAIN",
        "GEMINI_API_KEY",
        "OPENAI_API_KEY",
        "CLOUDINARY_CLOUD_NAME",
        "CLOUDINARY_API_KEY",
        "CLOUDINARY_API_SECRET",
        "SMTP_HOST",
        "SMTP_USER",
        "SMTP_PASSWORD",
        "RAZORPAY_KEY_ID",
        "RAZORPAY_KEY_SECRET",
        "RAZORPAY_WEBHOOK_SECRET",
        mode="before",
    )
    @classmethod
    def empty_str_to_none(cls, value: str | None) -> str | None:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def cookie_secure(self) -> bool:
        if self.COOKIE_SECURE is not None:
            return self.COOKIE_SECURE
        return self.APP_ENV in {"staging", "production"}

    @property
    def ai_configured(self) -> bool:
        if self.AI_PROVIDER == "gemini":
            return bool(self.GEMINI_API_KEY)
        if self.AI_PROVIDER == "openai":
            return bool(self.OPENAI_API_KEY)
        return False

    @property
    def payment_configured(self) -> bool:
        if self.PAYMENT_PROVIDER == "razorpay":
            return bool(self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET)
        return False


    def validate_deployment_settings(self) -> list[str]:
        """Return blocking configuration issues for staging/production environments."""
        if self.APP_ENV not in {"staging", "production"}:
            return []
        errors: list[str] = []
        if not self.DATABASE_URL:
            errors.append("DATABASE_URL must be set in staging/production.")
        elif self.DATABASE_URL.startswith("sqlite"):
            errors.append("DATABASE_URL must use PostgreSQL (not SQLite) in staging/production.")
        if not self.JWT_SECRET_KEY or len(self.JWT_SECRET_KEY) < 32:
            errors.append("JWT_SECRET_KEY must be at least 32 characters in staging/production.")
        elif "CHANGE_ME" in self.JWT_SECRET_KEY.upper() or "example" in self.JWT_SECRET_KEY.lower():
            errors.append("JWT_SECRET_KEY must not use an example/placeholder value.")
        if not self.cookie_secure:
            errors.append("COOKIE_SECURE must be true in HTTPS staging/production environments.")
        if self.APP_ENV == "production" and self.PAYMENT_PROVIDER == "razorpay":
            if self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_ID.startswith("rzp_test_"):
                errors.append("RAZORPAY_KEY_ID is still a test key in production mode.")
        if self.APP_ENV == "staging" and self.PAYMENT_PROVIDER == "razorpay":
            if self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_ID.startswith("rzp_live_"):
                errors.append("RAZORPAY_KEY_ID must not be a live key in staging.")
        if "localhost" in self.CORS_ORIGINS and self.APP_ENV == "production":
            errors.append("CORS_ORIGINS must not include localhost in production.")
        return errors


@lru_cache
def get_settings() -> Settings:
    return Settings()
