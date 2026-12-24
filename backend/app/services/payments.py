from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import hmac

from fastapi import HTTPException, status
import httpx

from app.core.config import Settings


@dataclass
class PaymentOrderResult:
    provider: str
    provider_order_id: str
    amount_paise: int
    currency: str
    key_id: str | None
    is_test_mode: bool


class PaymentProvider(ABC):
    provider_name: str

    @abstractmethod
    def create_order(self, *, amount_inr: Decimal, receipt: str, notes: dict[str, str]) -> PaymentOrderResult:
        """Create a payment order strictly on the server."""

    @abstractmethod
    def verify_checkout_signature(self, *, order_id: str, payment_id: str, signature: str) -> bool:
        """Verify client-returned payment signature using server secret."""

    @abstractmethod
    def verify_webhook_signature(self, *, raw_body: bytes, signature: str) -> bool:
        """Verify provider webhook signature over raw request payload."""


class UnconfiguredPaymentProvider(PaymentProvider):
    provider_name = "none"

    def create_order(self, *, amount_inr: Decimal, receipt: str, notes: dict[str, str]) -> PaymentOrderResult:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "PAYMENT_NOT_CONFIGURED",
                "message": (
                    "Payment gateway is not configured yet. Add RAZORPAY_KEY_ID and "
                    "RAZORPAY_KEY_SECRET (test mode first) in backend/.env."
                ),
            },
        )

    def verify_checkout_signature(self, *, order_id: str, payment_id: str, signature: str) -> bool:
        return False

    def verify_webhook_signature(self, *, raw_body: bytes, signature: str) -> bool:
        return False


class RazorpayProvider(PaymentProvider):
    provider_name = "razorpay"

    def __init__(self, key_id: str, key_secret: str, webhook_secret: str | None) -> None:
        self.key_id = key_id
        self.key_secret = key_secret
        self.webhook_secret = webhook_secret
        self.is_test_mode = key_id.startswith("rzp_test_")

    def create_order(self, *, amount_inr: Decimal, receipt: str, notes: dict[str, str]) -> PaymentOrderResult:
        amount_paise = int((Decimal(amount_inr) * 100).quantize(Decimal("1")))
        try:
            with httpx.Client(timeout=15) as client:
                resp = client.post(
                    "https://api.razorpay.com/v1/orders",
                    auth=(self.key_id, self.key_secret),
                    json={
                        "amount": amount_paise,
                        "currency": "INR",
                        "receipt": receipt[:40],
                        "notes": notes,
                    },
                )
            resp.raise_for_status()
            body = resp.json()
            return PaymentOrderResult(
                provider=self.provider_name,
                provider_order_id=str(body["id"]),
                amount_paise=amount_paise,
                currency="INR",
                key_id=self.key_id,
                is_test_mode=self.is_test_mode,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={"code": "PAYMENT_PROVIDER_ERROR", "message": "Unable to initiate payment order."},
            ) from exc

    def verify_checkout_signature(self, *, order_id: str, payment_id: str, signature: str) -> bool:
        payload = f"{order_id}|{payment_id}".encode("utf-8")
        expected = hmac.new(self.key_secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature.strip())

    def verify_webhook_signature(self, *, raw_body: bytes, signature: str) -> bool:
        if not self.webhook_secret:
            return False
        expected = hmac.new(self.webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature.strip())


def get_payment_provider(settings: Settings) -> PaymentProvider:
    if settings.PAYMENT_PROVIDER == "razorpay" and settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET:
        return RazorpayProvider(
            key_id=settings.RAZORPAY_KEY_ID,
            key_secret=settings.RAZORPAY_KEY_SECRET,
            webhook_secret=settings.RAZORPAY_WEBHOOK_SECRET,
        )
    return UnconfiguredPaymentProvider()
