import logging

from app.core.config import Settings

logger = logging.getLogger(__name__)


def _deliver_notice(*, to_email: str, subject: str, body: str, settings: Settings) -> bool:
    """Dev-safe email hook. Returns False when no real SMTP delivery occurred."""
    if not to_email:
        return False
    if settings.EMAIL_PROVIDER == "console":
        if settings.APP_ENV == "production":
            logger.warning("EMAIL_PROVIDER=console in production; email '%s' not delivered to %s", subject, to_email)
        else:
            logger.info("[DEV EMAIL] To=%s | Subject=%s | %s", to_email, subject, body)
        return False
    logger.warning("SMTP provider selected but not yet configured; skipping email '%s' to %s", subject, to_email)
    return False


def send_verification_email(*, to_email: str, token: str, settings: Settings) -> None:
    verify_url = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={token}"
    _deliver_notice(
        to_email=to_email,
        subject="Verify your LocalLift email",
        body=f"Verify link: {verify_url}",
        settings=settings,
    )


def send_password_reset_email(*, to_email: str, token: str, settings: Settings) -> None:
    reset_url = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
    _deliver_notice(
        to_email=to_email,
        subject="Reset your LocalLift password",
        body=f"Reset link: {reset_url}",
        settings=settings,
    )


def send_invoice_notification(*, to_email: str | None, event: str, invoice_number: str, settings: Settings) -> bool:
    if not to_email:
        return False
    return _deliver_notice(
        to_email=to_email,
        subject=f"LocalLift Invoice {invoice_number} — {event}",
        body=f"Invoice {invoice_number} event: {event}",
        settings=settings,
    )


def send_subscription_notification(*, to_email: str | None, event: str, plan_name: str, settings: Settings) -> bool:
    if not to_email:
        return False
    return _deliver_notice(
        to_email=to_email,
        subject=f"LocalLift Subscription — {event}",
        body=f"Plan: {plan_name} | Event: {event}",
        settings=settings,
    )
