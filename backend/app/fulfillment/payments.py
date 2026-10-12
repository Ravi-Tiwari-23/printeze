import secrets
from dataclasses import asdict, dataclass
from typing import Protocol

from app.core.config import settings


@dataclass(frozen=True)
class PaymentIntent:
    id: str
    provider: str
    amount: str
    currency: str
    status: str
    development_only: bool


class PaymentProvider(Protocol):
    def create_checkout(self, order) -> PaymentIntent: ...


class DevelopmentPaymentProvider:
    def create_checkout(self, order) -> PaymentIntent:
        return PaymentIntent(id=f"dev_{secrets.token_urlsafe(18)}", provider="development",
                             amount=str(order.total), currency="INR", status="REQUIRES_CONFIRMATION",
                             development_only=True)


class RazorpayPaymentProvider:
    def create_checkout(self, order) -> PaymentIntent:
        if not settings.razorpay_key_id or not settings.razorpay_key_secret:
            raise RuntimeError("Razorpay credentials are not configured")
        raise RuntimeError("Razorpay live checkout requires an enabled provider adapter")


def payment_provider() -> PaymentProvider:
    if settings.app_env == "production":
        return RazorpayPaymentProvider()
    return DevelopmentPaymentProvider()


def serialize_intent(intent: PaymentIntent) -> dict:
    return asdict(intent)
