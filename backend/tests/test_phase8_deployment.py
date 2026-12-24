from app.core.config import Settings
from app.core.database import normalize_database_url


def test_normalize_database_url_converts_legacy_postgres_prefixes() -> None:
    assert (
        normalize_database_url("postgres://user:pass@host:5432/db?sslmode=require")
        == "postgresql+psycopg://user:pass@host:5432/db?sslmode=require"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/db?sslmode=require")
        == "postgresql+psycopg://user:pass@host:5432/db?sslmode=require"
    )
    assert (
        normalize_database_url("postgresql+psycopg://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert normalize_database_url("sqlite:///tmp/test.db") == "sqlite:///tmp/test.db"


def test_deployment_settings_validation_for_staging_and_production() -> None:
    dev = Settings(APP_ENV="development", DATABASE_URL=None, JWT_SECRET_KEY=None)
    assert dev.validate_deployment_settings() == []

    bad_staging = Settings(
        APP_ENV="staging",
        DATABASE_URL="sqlite:///local.db",
        JWT_SECRET_KEY="short",
        COOKIE_SECURE=False,
        PAYMENT_PROVIDER="razorpay",
        RAZORPAY_KEY_ID="rzp_live_should_not_be_in_staging",
    )
    issues = bad_staging.validate_deployment_settings()
    assert any("PostgreSQL" in msg for msg in issues)
    assert any("32 characters" in msg for msg in issues)
    assert any("COOKIE_SECURE" in msg for msg in issues)
    assert any("must not be a live key" in msg for msg in issues)

    bad_prod = Settings(
        APP_ENV="production",
        DATABASE_URL="postgresql+psycopg://u:p@h:5432/db?sslmode=require",
        JWT_SECRET_KEY="a" * 40,
        COOKIE_SECURE=True,
        CORS_ORIGINS="http://localhost:3000",
        PAYMENT_PROVIDER="razorpay",
        RAZORPAY_KEY_ID="rzp_test_should_not_be_in_prod",
    )
    prod_issues = bad_prod.validate_deployment_settings()
    assert any("localhost" in msg for msg in prod_issues)
    assert any("still a test key" in msg for msg in prod_issues)

    good_staging = Settings(
        APP_ENV="staging",
        DATABASE_URL="postgresql+psycopg://u:p@h:5432/db?sslmode=require",
        JWT_SECRET_KEY="s" * 48,
        COOKIE_SECURE=True,
        CORS_ORIGINS="https://staging.locallift.in",
        FRONTEND_URL="https://staging.locallift.in",
        PAYMENT_PROVIDER="razorpay",
        RAZORPAY_KEY_ID="rzp_test_valid123",
    )
    assert good_staging.validate_deployment_settings() == []
