from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import hmac
import json

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.core.database import configure_database
from app.models.billing import BusinessSubscription, PlanEntitlement, SubscriptionPlan
from app.models.user import User
from app.scripts.seed_plans import seed_subscription_plans
from app.services import payments as payments_service
from app.services.entitlements import get_effective_subscription


def _csrf(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("ll_csrf_token")
    return {"X-CSRF-Token": token} if token else {}


def _setup_tenant(client: TestClient, *, email: str, name: str, slug: str) -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"Owner {slug}",
            "email": email,
            "password": "StrongPassword9",
            "preferred_language": "en",
        },
    )
    assert reg.status_code == 201
    cats = client.get("/api/v1/categories/business").json()["data"]
    biz = client.post(
        "/api/v1/businesses",
        json={"name": name, "slug": slug, "category_id": cats[0]["id"], "city": "Pune"},
        headers=_csrf(client),
    )
    assert biz.status_code == 201
    return biz.json()["data"]["id"]


def test_phase5_migration_upgrade_downgrade(tmp_path) -> None:
    db_file = tmp_path / "phase5_mig.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "head")
    eng = configure_database(db_url)
    assert eng is not None
    tables = set(inspect(eng).get_table_names())
    expected = {
        "invoices",
        "invoice_items",
        "invoice_payments",
        "subscription_plans",
        "plan_entitlements",
        "business_subscriptions",
        "payment_transactions",
        "payment_webhook_events",
        "billing_history",
        "subscription_audit_logs",
    }
    assert expected.issubset(tables)
    eng.dispose()

    command.downgrade(cfg, "20261224_0003")
    eng2 = configure_database(db_url)
    assert eng2 is not None
    assert expected.isdisjoint(set(inspect(eng2).get_table_names()))
    eng2.dispose()

    command.upgrade(cfg, "head")
    configure_database(None)


def test_invoices_tax_partial_payments_pdf_and_isolation(client: TestClient) -> None:
    _setup_tenant(client, email="inv5@shop.in", name="Sahyadri Masale", slug="sahyadri-masale")

    # Create invoice with explicit 18% GST & discount
    res = client.post(
        "/api/v1/invoices",
        json={
            "invoice_number": "INV-2026-01",
            "customer_name": "Rohan Kulkarni",
            "customer_phone": "+919820001234",
            "discount_amount": "100.00",
            "tax_enabled": True,
            "tax_label": "GST",
            "tax_rate_percent": "18.00",
            "items": [{"description": "Masala Pack", "quantity": 2, "unit_price": "550.00"}],
        },
        headers=_csrf(client),
    )
    assert res.status_code == 201
    inv = res.json()["data"]
    # Subtotal = 1100, Discount = 100, Taxable = 1000, GST 18% = 180, Total = 1180
    assert inv["subtotal"] == "1100.00"
    assert inv["tax_amount"] == "180.00"
    assert inv["total_amount"] == "1180.00"
    inv_id = inv["id"]

    # Duplicate invoice number rejected
    dup = client.post(
        "/api/v1/invoices",
        json={
            "invoice_number": "INV-2026-01",
            "customer_name": "Other",
            "items": [{"description": "Item", "quantity": 1, "unit_price": "100.00"}],
        },
        headers=_csrf(client),
    )
    assert dup.status_code == 409

    # Partial payment -> partially_paid
    p1 = client.post(
        f"/api/v1/invoices/{inv_id}/payments",
        json={"amount": "500.00", "method": "upi"},
        headers=_csrf(client),
    )
    assert p1.status_code == 201
    assert p1.json()["data"]["status"] == "partially_paid"
    assert p1.json()["data"]["amount_due"] == "680.00"

    # Overpayment blocked
    assert (
        client.post(
            f"/api/v1/invoices/{inv_id}/payments",
            json={"amount": "900.00", "method": "cash"},
            headers=_csrf(client),
        ).status_code
        == 400
    )

    # Final payment -> paid
    p2 = client.post(
        f"/api/v1/invoices/{inv_id}/payments",
        json={"amount": "680.00", "method": "cash"},
        headers=_csrf(client),
    )
    assert p2.status_code == 201
    assert p2.json()["data"]["status"] == "paid"

    # Real PDF generated
    pdf = client.get(f"/api/v1/invoices/{inv_id}/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF-")

    # Summary KPIs accurate
    summary = client.get("/api/v1/invoices/summary").json()["data"]
    assert summary["paid_invoices"] == 1
    assert summary["total_received"] == "1180.00"

    # Tenant isolation
    client.post("/api/v1/auth/logout", headers=_csrf(client))
    _setup_tenant(client, email="other5@shop.in", name="Other Shop", slug="other-shop-5")
    assert client.get(f"/api/v1/invoices/{inv_id}").status_code == 404
    assert client.get(f"/api/v1/invoices/{inv_id}/pdf").status_code == 404


def test_plans_entitlements_payments_webhooks_and_grace_period(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    assert seed_subscription_plans(db_session) == 4
    assert seed_subscription_plans(db_session) == 0

    biz_id = _setup_tenant(client, email="pay@shop.in", name="Growth Shop", slug="growth-shop")

    # Lower Free plan max_products to 1 for quick entitlement test
    free_plan = db_session.scalars(select(SubscriptionPlan).where(SubscriptionPlan.code == "free")).one()
    mp = db_session.scalars(
        select(PlanEntitlement).where(PlanEntitlement.plan_id == free_plan.id, PlanEntitlement.key == "max_products")
    ).one()
    mp.int_value = 1
    db_session.commit()

    # First product succeeds, second hits PLAN_LIMIT_REACHED
    assert (
        client.post(
            "/api/v1/products",
            json={"name": "Item 1", "price": "100.00", "status": "active"},
            headers=_csrf(client),
        ).status_code
        == 201
    )
    blocked = client.post(
        "/api/v1/products",
        json={"name": "Item 2", "price": "200.00", "status": "active"},
        headers=_csrf(client),
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "PLAN_LIMIT_REACHED"

    # Unconfigured payment gateway returns 503
    unconf = client.post("/api/v1/billing/checkout", json={"plan_code": "growth"}, headers=_csrf(client))
    assert unconf.status_code == 503
    assert unconf.json()["error"]["code"] == "PAYMENT_NOT_CONFIGURED"

    # Mock RazorpayProvider with deterministic test secrets
    fake_secret = "test_rzp_secret_123"
    fake_wh_secret = "test_wh_secret_456"

    class FakeRazorpay:
        provider_name = "razorpay"

        def create_order(self, *, amount_inr: Decimal, receipt: str, notes: dict[str, str]):
            return payments_service.PaymentOrderResult(
                provider="razorpay",
                provider_order_id="order_test_001",
                amount_paise=int(amount_inr * 100),
                currency="INR",
                key_id="rzp_test_abc",
                is_test_mode=True,
            )

        def verify_checkout_signature(self, *, order_id: str, payment_id: str, signature: str) -> bool:
            expected = hmac.new(fake_secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, signature)

        def verify_webhook_signature(self, *, raw_body: bytes, signature: str) -> bool:
            expected = hmac.new(fake_wh_secret.encode(), raw_body, hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, signature)

    monkeypatch.setattr(payments_service, "get_payment_provider", lambda _s: FakeRazorpay())
    import app.api.v1.billing as billing_module
    monkeypatch.setattr(billing_module, "get_payment_provider", lambda _s: FakeRazorpay())

    # Server creates order
    co = client.post("/api/v1/billing/checkout", json={"plan_code": "growth"}, headers=_csrf(client))
    assert co.status_code == 201
    assert co.json()["data"]["provider_order_id"] == "order_test_001"

    # Invalid signature does NOT activate subscription
    bad_v = client.post(
        "/api/v1/billing/verify-payment",
        json={"provider_order_id": "order_test_001", "provider_payment_id": "pay_001", "signature": "bad_sig_value"},
        headers=_csrf(client),
    )
    assert bad_v.status_code == 400
    assert client.get("/api/v1/billing/subscription").json()["data"]["plan"]["code"] == "free"

    # Valid signature activates Growth plan & issues receipt!
    good_sig = hmac.new(fake_secret.encode(), b"order_test_001|pay_001", hashlib.sha256).hexdigest()
    ok_v = client.post(
        "/api/v1/billing/verify-payment",
        json={"provider_order_id": "order_test_001", "provider_payment_id": "pay_001", "signature": good_sig},
        headers=_csrf(client),
    )
    assert ok_v.status_code == 200
    assert client.get("/api/v1/billing/subscription").json()["data"]["plan"]["code"] == "growth"

    # Adding second product now succeeds under Growth plan
    assert (
        client.post(
            "/api/v1/products",
            json={"name": "Item 2", "price": "200.00", "status": "active"},
            headers=_csrf(client),
        ).status_code
        == 201
    )

    # Webhook signature & idempotency check
    wh_payload = json.dumps(
        {"id": "evt_001", "event": "payment.captured", "payload": {"payment": {"entity": {"order_id": "order_test_001", "id": "pay_001"}}}}
    ).encode()
    assert client.post("/api/v1/billing/webhooks/razorpay", content=wh_payload, headers={"X-Razorpay-Signature": "wrong"}).status_code == 400

    wh_sig = hmac.new(fake_wh_secret.encode(), wh_payload, hashlib.sha256).hexdigest()
    wh1 = client.post("/api/v1/billing/webhooks/razorpay", content=wh_payload, headers={"X-Razorpay-Signature": wh_sig, "X-Razorpay-Event-Id": "evt_001"})
    assert wh1.status_code == 200 and wh1.json()["data"]["duplicate"] is False

    wh2 = client.post("/api/v1/billing/webhooks/razorpay", content=wh_payload, headers={"X-Razorpay-Signature": wh_sig, "X-Razorpay-Event-Id": "evt_001"})
    assert wh2.status_code == 200 and wh2.json()["data"]["duplicate"] is True

    # Billing history contains receipt
    hist = client.get("/api/v1/billing/history").json()["data"]
    assert len(hist["receipts"]) == 1

    # Super Admin billing overview RBAC check
    assert client.get("/api/v1/admin/billing").status_code == 403
    user = db_session.scalars(select(User).where(User.email == "pay@shop.in")).one()
    user.platform_role = "super_admin"
    db_session.commit()
    ab = client.get("/api/v1/admin/billing").json()["data"]
    assert ab["active_paid_subscriptions"] == 1
    assert ab["estimated_mrr_inr"] == "499.00"

    # Expiry & grace period fallback to free without deleting products
    sub = db_session.scalars(select(BusinessSubscription).where(BusinessSubscription.business_id == free_plan.id)).first()
    import uuid
    sub = db_session.scalars(select(BusinessSubscription).where(BusinessSubscription.business_id == uuid.UUID(biz_id))).one()
    sub.current_period_end = datetime.now(timezone.utc) - timedelta(days=10)
    db_session.commit()
    _, eff_plan = get_effective_subscription(db_session, uuid.UUID(biz_id))
    assert eff_plan is not None and eff_plan.code == "free"
    # Both existing products preserved after expiry!
    assert client.get("/api/v1/products").json()["meta"]["total"] == 2
